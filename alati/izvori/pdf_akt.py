#!/usr/bin/env python3
"""Izdvajanje jednog akta iz teksta celog broja službenog glasila.

PIS za akte koji postoje samo kao PDF daje ceo broj glasila (tekst izvlači
`pdf_tekst.py`). Akt se nalazi po naslovu iz registra: naslov se traži
približno (slova bez razmaka i dijakritika, po delovima, pa greške OCR-a u
pojedinim slovima ne smetaju), uz preskakanje sadržaja broja. Akt počinje
rednim brojem / preambulom („Na osnovu …“) ispred ukaza ili naslova, a
završava se na početku sledećeg akta (redni broj, ili „Na osnovu …“ pa vrsta
akta: UKAZ, ZAKON, UREDBA …) ili na kraju broja (sadržaj, oglasi).

Izlaz po aktu: `<keš>/pis/pdf-akti/<id>/izvorni.txt`, jedan pasus po liniji
(ulaz za `alati/ingest.py`), i `<keš>/pis/pdf-akti/izvestaj.jsonl` sa
ishodom za svaki akt (nađen / nije nađen / nema redni broj, poklapanje
naslova, broj znakova i članova).

Upotreba:
    python alati/izvori/pdf_akt.py [--kes PUTANJA] [--ogranicenje N]
"""
from __future__ import annotations

import argparse
import bisect
import functools
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pis import PODRAZUMEVANI_KES, REGISTAR, latinica, log, ucitaj_jsonl, upisi_atomicno  # noqa: E402

# zaglavlja strana: „Broj 5 – Strana 12“, „Strana 12 – Broj 5“, „SLUŽBENI LIST SCG …“, „Sreda, 27. jun 2001.“
ZAGLAVLJE_RE = re.compile(
    r"^(?:(?:Broj|Strana|Str\.)\s*\d+\b.{0,60}"
    r"|(?:\d{1,4}\s+)?SLU[ŽZ]BENI\s+(?:LIST|GLASNIK)\b[^,;]{0,60}"
    r"|\d{1,4}\s+\d{1,2}\.\s*\w+\s+\d{4}\.?|\d{1,2}\.\s*\w+\s+\d{4}\.?\s+\d{1,4}"
    r"|(?:Ponedeljak|Utorak|Sreda|Četvrtak|Petak|Subota|Nedelja),?\s+\d{1,2}\.\s*\w+\s+\d{4}\.?)$",
    re.I)
NASLOV_STRANE_RE = re.compile(r"^(?:MEĐUNARODNI UGOVORI|M\s?E\s?Đ\s?U\s?N\s?A\s?R\s?O\s?D\s?N\s?I\s+U\s?G\s?O\s?V\s?O\s?R\s?I)$", re.I)
SADRZAJ_RE = re.compile(r"(?:_\s?){4,}|(?:[–—-]\s){4,}|(?:\.\s?){4,}|…{2,}")
POCETAK_TELA_RE = re.compile(r"^\s*(?:Na osnovu|U\s?K\s?A\s?Z|[A-ZČĆŽŠĐ][A-ZČĆŽŠĐ ]{3,})")
CLAN_RE = re.compile(r"^Član\s+\d+[a-z]?\.?$")
# „Član ]“, „Clan l.“ i sl. posle OCR-a
CLAN_OCR_RE = re.compile(r"^[ČCc]lan\s+(\d+[a-z]?|[\]\[|lIi!])\s*\.?$")
NABRAJANJE_RE = re.compile(r"^(?:\d+[a-z]?\)|[a-zа-я]\)|\(\d+\)|[-–•]\s)")
ZAVRSNI = (".", ":", ";", "!", "?")


def tekst_broja(r: dict) -> str:
    """Tekst broja glasila iz `pdf-tekst/<sha>.json`, u latinici, bez zaglavlja strana."""
    redovi = []
    for s in r["strane"]:
        for red in latinica(s.get("tekst") or "").splitlines():
            if ZAGLAVLJE_RE.match(red.strip()) or NASLOV_STRANE_RE.match(red.strip()):
                continue
            redovi.append(red.rstrip())
        redovi.append("")
    return "\n".join(redovi)


def _norm(t: str) -> tuple[str, list[int]]:
    """Samo mala slova a–z (bez dijakritika, razmaka i interpunkcije) i, za svako,
    položaj u originalnom tekstu. Tako „Z A K O N“, prelom reda i sitne razlike
    u pisanju ne smetaju poređenju."""
    znaci, pozicije = [], []
    for i, c in enumerate(t):
        c = c.lower()
        if c == "đ":
            c = "d"
        elif not ("a" <= c <= "z"):
            c = unicodedata.normalize("NFKD", c)[:1]
            if not ("a" <= c <= "z"):
                continue
        znaci.append(c)
        pozicije.append(i)
    return "".join(znaci), pozicije


def kljuc_naslova(naziv: str) -> str:
    """Naziv bez dodataka PIS-a u zagradi („(sa tekstom Konvencije)“), normalizovan."""
    naziv = re.sub(r"\([^)]*\)", " ", naziv)
    return _norm(naziv)[0]


def nadji_naslov(norm: str, kljuc: str, duzina: int = 14, korak: int = 7) -> list[tuple[int, float]]:
    """Mesta u normalizovanom tekstu gde počinje naslov (približno: delovi naslova
    glasaju za početak, pa greške OCR-a u pojedinim slovima ne smetaju)."""
    kljuc = kljuc[:120]
    if len(kljuc) < 4:  # prazan naziv (ili samo dodatak u zagradi): nema šta da se traži
        return []
    delovi = [(o, kljuc[o:o + duzina]) for o in range(0, max(1, len(kljuc) - duzina + 1), korak)]
    glasovi: dict[int, set[int]] = {}
    for o, d in delovi:
        k = norm.find(d)
        while k != -1:
            # naslov pri samom početku teksta (ili OCR ispustio prva slova): ne pre znaka 0
            glasovi.setdefault(max(0, k - o) // 20, set()).add(o)
            k = norm.find(d, k + 1)
    rezultat = []
    for kanta, ofseti in glasovi.items():
        udeo = len(ofseti) / len(delovi)
        if udeo >= 0.4:
            rezultat.append((kanta * 20, udeo))
    # susedne kante istog mesta: zadrži bolju
    rezultat.sort()
    spojeno: list[tuple[int, float]] = []
    for poz, u in rezultat:
        if spojeno and poz - spojeno[-1][0] <= 40:
            if u > spojeno[-1][1]:
                spojeno[-1] = (poz, u)
        else:
            spojeno.append((poz, u))
    return spojeno


VRSTE_AKTA = (r"U\s?K\s?A\s?Z|Z\s?A\s?K\s?O\s?N|ZAKONIK|UREDB[AU]|ODLUK[AU]|PRAVILNIK|RE[ŠS]ENJE|"
              r"NAREDB[AU]|UPUTSTVO|ZAKLJU[ČC]AK|PROGRAM|STRATEGIJ[AU]|POSLOVNIK|STATUT|"
              r"AUTENTI[ČC]NO TUMA[ČC]ENJE|ISPRAVK[AU]|NAREDB[AU]|PREPORUK[AU]|DEKLARACIJ[AU]|REZOLUCIJ[AU]")
# početak sledećeg akta: redni broj u broju glasila, ili „Na osnovu …“ pa (u par redova) vrsta akta
REDNI_RED_RE = re.compile(r"^\d{1,3}\.\s*$")
VRSTA_RED_RE = re.compile(rf"^(?:{VRSTE_AKTA})\s*$")
KRAJ_BROJA_RE = re.compile(r"^(?:S\s?A\s?D\s?R\s?[ŽZ]\s?A\s?J|.*PRETPLAT)", re.I)


def _je_sadrzaj(redovi: list[str], i: int) -> bool:
    return bool(SADRZAJ_RE.search("\n".join(redovi[max(0, i - 2):i + 6])))


def _pocetak_akta(redovi: list[str], i: int) -> bool:
    red = redovi[i].strip()
    if REDNI_RED_RE.match(red):
        sledeci = next((r.strip() for r in redovi[i + 1:i + 4] if r.strip()), "")
        return bool(POCETAK_TELA_RE.match(sledeci)) and not _je_sadrzaj(redovi, i)
    if red.startswith("Na osnovu"):
        return any(VRSTA_RED_RE.match(r.strip()) for r in redovi[i + 1:i + 12])
    return False


@functools.lru_cache(maxsize=1)  # main() obrađuje akte grupisane po broju glasila
def _priprema(tekst: str) -> tuple[str, tuple[int, ...], tuple[str, ...], tuple[int, ...]]:
    """Normalizovan tekst i redovi broja, jednom po broju (više akata deli isti broj).
    Vraća torke, jer je rezultat keširan i deli se između poziva."""
    norm, poz = _norm(tekst)
    redovi = tekst.splitlines()
    pocetak_reda, k = [], 0
    for r in redovi:
        pocetak_reda.append(k)
        k += len(r) + 1
    return norm, tuple(poz), tuple(redovi), tuple(pocetak_reda)


def izdvoji(tekst: str, naziv: str) -> tuple[str, float] | None:
    """Deo teksta broja koji pripada aktu: od preambule/ukaza ispred naslova
    do početka sledećeg akta. Drugi podatak je sigurnost nalaženja naslova."""
    norm, poz, redovi, pocetak_reda = _priprema(tekst)
    nadjeno = nadji_naslov(norm, kljuc_naslova(naziv))
    if not nadjeno:
        return None
    def red_od(znak: int) -> int:
        return bisect.bisect_right(pocetak_reda, znak) - 1
    # prvo pojavljivanje naslova van sadržaja broja (to je ukaz ili sam naslov akta)
    kandidati = [(red_od(poz[n]), u) for n, u in nadjeno]
    kandidati = [(r, u) for r, u in kandidati if not _je_sadrzaj(redovi, r)]
    if not kandidati:
        return None
    najbolja = max(u for _, u in kandidati)
    r0, u = next((r, u) for r, u in kandidati if u >= najbolja - 0.15)
    # nazad do početka ovog akta (redni broj ili „Na osnovu“), najviše 15 redova
    start = r0
    for j in range(r0, max(-1, r0 - 16), -1):
        if _pocetak_akta(redovi, j):
            start = j
            break
    else:
        while start > 0 and redovi[start - 1].strip() and len(redovi[start - 1]) < 60:
            start -= 1
    # napred do početka sledećeg akta; preskače ukaz i naslov ovog akta
    # (prvi član prepoznaje i OCR varijante, i ne traži se dalje od početka sledećeg akta,
    # da se dva akta ne spoje kad prvi nema prepoznatljiv „Član 1.“)
    clan1 = r0
    for j in range(r0 + 1, len(redovi)):
        red = redovi[j].strip()
        if CLAN_OCR_RE.match(red):
            clan1 = j
            break
        if _pocetak_akta(redovi, j) or KRAJ_BROJA_RE.match(red):
            break
    kraj = len(redovi)
    for j in range(max(clan1, r0 + 1), len(redovi)):
        if _pocetak_akta(redovi, j) or KRAJ_BROJA_RE.match(redovi[j].strip()):
            kraj = j
            break
    deo = "\n".join(redovi[start:kraj])
    deo = re.sub(r"^\s*\d{1,3}\.\s*\n", "", deo)
    return deo, u


def _clan(red: str) -> str:
    m = CLAN_OCR_RE.match(red)
    if not m:
        return red
    broj = m.group(1) if m.group(1)[0].isdigit() else "1"
    return f"Član {broj}."


def spoji_pasuse(tekst: str) -> str:
    """Prelomljene redove PDF-a spaja u pasuse (jedan pasus po liniji)."""
    pasusi: list[str] = []
    for blok in re.split(r"\n\s*\n", tekst):
        redovi = [_clan(r.strip()) for r in blok.splitlines() if r.strip()]
        if not redovi:
            continue
        sirina = max(len(r) for r in redovi)
        tekuci = ""
        for k, red in enumerate(redovi):
            nov = (not tekuci or CLAN_RE.match(red) or CLAN_RE.match(tekuci)
                   or NABRAJANJE_RE.match(red)
                   or (red.isupper() and not tekuci.isupper())
                   or (tekuci.endswith(ZAVRSNI) and len(redovi[k - 1]) < 0.8 * sirina))
            if nov:
                if tekuci:
                    pasusi.append(tekuci)
                tekuci = red
            elif re.search(r"[a-zčćžšđ]-$", tekuci) and red[:1].islower():
                tekuci = tekuci[:-1] + red  # rastavljena reč
            else:
                tekuci += " " + red
        if tekuci:
            pasusi.append(tekuci)
    return "\n".join(re.sub(r"\s+", " ", p) for p in pasusi) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kes", type=Path, default=Path(os.environ.get("SERBIANLAW_KES", PODRAZUMEVANI_KES)))
    ap.add_argument("--ogranicenje", type=int)
    ap.add_argument("--prag", type=float, default=0.6, help="najmanje poklapanje naslova")
    a = ap.parse_args(argv)
    izlaz = a.kes / "pis" / "pdf-akti"
    izlaz.mkdir(parents=True, exist_ok=True)
    izvestaj, brojac = [], {}
    akti = ucitaj_jsonl(REGISTAR / "pis" / "pdf.jsonl")
    if a.ogranicenje:
        akti = akti[:a.ogranicenje]
    # grupisano po broju glasila: tekst broja se čita i priprema jednom i odmah pušta
    # (u memoriji je samo jedan broj); izveštaj ostaje u redosledu iz pdf.jsonl
    redosled = sorted(range(len(akti)), key=lambda i: akti[i]["izvori"]["pis"].get("sha256") or "")
    tekst_sha, tekst = None, ""
    for i in redosled:
        akt = akti[i]
        pis = akt["izvori"]["pis"]
        sha = pis.get("sha256")
        f = a.kes / "pis" / "pdf-tekst" / f"{sha}.json"
        unos = {"id": akt["id"], "reg_id": pis["reg_id"]}
        if not sha or not f.exists():
            unos["ishod"] = "nema-teksta"
        else:
            if sha != tekst_sha:
                tekst_sha, tekst = sha, tekst_broja(json.loads(f.read_text("utf-8")))
            r = izdvoji(tekst, akt.get("naziv_lat") or akt.get("naziv") or "")
            if r is None:
                unos["ishod"] = "nije-nadjen"
            else:
                deo, p = r
                pasusi = spoji_pasuse(deo)
                unos.update(poklapanje=round(p, 2), znakova=len(pasusi),
                            clanova=sum(1 for x in pasusi.splitlines() if CLAN_RE.match(x)))
                unos["ishod"] = "nadjen" if p >= a.prag else "sumnjiv"
                d = izlaz / akt["id"]
                d.mkdir(exist_ok=True)
                upisi_atomicno(d / "izvorni.txt", pasusi)
        brojac[unos["ishod"]] = brojac.get(unos["ishod"], 0) + 1
        izvestaj.append((i, unos))
    izvestaj.sort(key=lambda x: x[0])
    upisi_atomicno(izlaz / "izvestaj.jsonl",
                   "".join(json.dumps(u, ensure_ascii=False) + "\n" for _, u in izvestaj))
    log("pdf-akti: " + ", ".join(f"{k} {v}" for k, v in sorted(brojac.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
