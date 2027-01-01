#!/usr/bin/env python3
"""Koji je broj Službenog glasnika poslednji menjao svaki član: `registar/izmene-clanova.json`.

PIS u prečišćenom tekstu ispod izmenjenog člana daje napomenu („*Službeni glasnik RS, broj 75/2014“), a
izmenjene delove označava klasom `v2-…-N` (N je broj zvezdica u napomeni). Tekst propisa te napomene ne
sadrži (`pis_tekst.py` ih izostavlja), a iz njih se vidi od kada važi današnji tekst člana, i kad raniji
tekst akta nemamo: član sa napomenom od izmene iz broja 75/2014, a član bez ijedne napomene od početka akta.

Oprez, uvek ka „ne znamo“:

- izmena koju PIS nije označio ni kod jednog člana (`bez_oznake`) mogla je da menja bilo koji član, pa se
  uzima da je menjala svaki koji nema kasniju oznaku;
- član sa izmenjenim delom bez napomene, ili sa napomenom bez broja, ide u `nejasni`: za njega važi samo
  datum poslednje izmene celog akta;
- član menjan i brojem Glasnika koji nije među izmenama akta (usklađeni iznosi poreza) ima ga u `kasnije`;
- akt čija se strana ne poklapa sa `izvorni.txt` i `clanovi.json` u korpusu se preskače.

    python alati/izmene_clanova.py <direktorijum sa HTML stranama {guid}.html>   # upis
    python alati/izmene_clanova.py --proveri                                     # registar prema korpusu
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

KOREN = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOREN / "alati"), str(KOREN / "alati" / "izvori")]

import ingest  # noqa: E402
import pis_tekst  # noqa: E402

REGISTAR = KOREN / "registar" / "izmene-clanova.json"
# „*Službeni glasnik RS, broj 75/2014“, u tabelama i „1Službeni …“
NAPOMENA_RE = re.compile(r"^(?:(\*+)\s*\d*|(\d{1,2}))\s*[„\"]?\s*Službeni (?:glasnik|list)\b", re.I)
VIDI_RE = re.compile(r"\([Vv]idi\b[^()]*?(\d{1,3}/\d{4})")
BROJ_RE = re.compile(r"\b(\d{1,3}/\d{4})\b")
OZNAKA_DELA_RE = re.compile(r'class="\s*v2-[a-z-]+?-(\d+)\s*"', re.I)
# ista izmena objavljena dva puta: Amandmani I–XXIX na Ustav su u broju 115/2021, a na snazi su od proglašenja u
# broju 16/2022 (mcp/podaci/vazenje.json); PIS članove označava samo prvim brojem
ISTA_IZMENA = {"ustav-rs": {"115/2021": "16/2022"}}
NASLOV_RE = re.compile(r'class="\s*(?:bold|italik|v2-(?:bold|italik)-\d+)\s*"', re.I)


def _tekst(sadrzaj: str) -> str:
    t = html.unescape(pis_tekst.TAG_RE.sub("", re.sub(r"<br\s*/?>", " ", sadrzaj, flags=re.I)))
    return ingest.u_latinicu(re.sub(r"\s+", " ", t.replace("\xa0", " ")).strip())


def oznake(telo: str) -> dict:
    """{"clanovi": {broj člana: [brojevi glasnika]}, "nejasni": [broj], "ponovljeni": [broj]} za osnovne članove."""
    clanovi: dict[str, set[str]] = {}
    nejasni: set[str] = set()
    ponovljeni: set[str] = set()
    delovi: dict[str, int] = {}    # član → najveći broj zvezdica među izmenjenim delovima
    zvezdice: dict[str, int] = {}  # član → najveći broj zvezdica među napomenama
    clan, ceka, pre_je_naslov, ceka_deo, bez_broja = None, set(), False, 0, False
    nedovrseni: set[str] = set()   # napomena bez broja glasnika; broj može da bude u sledećem redu
    for atributi, sadrzaj in pis_tekst._pasusi(telo):
        t = _tekst(sadrzaj)
        if not t:
            continue
        if ingest.NEUNETE_RE.match(t) or ingest.SAMOSTALNI_RE.match(t):
            break
        if bez_broja and pis_tekst.SAMO_BROJ_GLASNIKA_RE.fullmatch(t) and BROJ_RE.search(t):
            nedovrseni.discard(clan)
            clanovi.setdefault(clan, set()).update(BROJ_RE.findall(t))
            bez_broja = False
            continue
        bez_broja = False
        if n := NAPOMENA_RE.match(t):
            brojevi = set(BROJ_RE.findall(t))
            if pre_je_naslov:
                ceka |= brojevi       # napomena uz naslov ispred sledećeg člana
            if clan is not None:
                if not pre_je_naslov:
                    clanovi[clan] |= brojevi
                    zvezdice[clan] = max(zvezdice.get(clan, 0), len(n[1]) if n[1] else int(n[2]))
                    if not brojevi:
                        bez_broja = clan not in nedovrseni
                        nedovrseni.add(clan)
            continue
        m = ingest.CLAN_RE.match(re.sub(r"\*+$", "", t).strip())
        if m:
            clan = m.group(1)
            if clan in clanovi:
                ponovljeni.add(clan)
            clanovi.setdefault(clan, set()).update(ceka)
            if ceka_deo and not ceka:
                nejasni.add(clan)
            ceka, ceka_deo, pre_je_naslov = set(), 0, False
            continue
        deo = max((int(x) for x in OZNAKA_DELA_RE.findall(atributi + sadrzaj)), default=0)
        pre_je_naslov = bool(NASLOV_RE.search(atributi))
        if pre_je_naslov:
            ceka_deo = max(ceka_deo, deo)
            continue
        ceka_deo = 0
        if clan is None:
            continue
        # „Brisan je raniji stav 4. (vidi član 4. Zakona - 99/2011-3)“
        if ingest.NAPOMENA_RE.match(t) or ingest.NAPOMENA_IZDAVACA_RE.match(t):
            brojevi = VIDI_RE.findall(t)
            clanovi[clan].update(brojevi)
            if not brojevi and ingest.NAPOMENA_RE.match(t):
                nejasni.add(clan)
        if deo:
            delovi[clan] = max(delovi.get(clan, 0), deo)
    nejasni |= nedovrseni | {c for c, n in delovi.items() if n > zvezdice.get(c, 0)}
    return {"clanovi": {c: sorted(b, key=_red) for c, b in clanovi.items()}, "nejasni": sorted(nejasni),
            "ponovljeni": sorted(ponovljeni)}


def _red(broj: str) -> tuple[int, int]:
    b, g = broj.split("/")
    return int(g), int(b)


def zapis(telo: str, meta: dict, clanovi: dict) -> dict | str:
    """Unos registra za akt, ili razlog (str) zašto se preskače."""
    o = oznake(telo)
    osnovni = [c["broj"] for c in clanovi["clanovi"] if "samostalni_clan" not in c and "jedinica" not in c]
    ponovljeni = set(o["ponovljeni"]) | {c for c in osnovni if osnovni.count(c) > 1}
    nenadjeni = {c for c in osnovni if c not in o["clanovi"]}  # npr. zaglavlje „Čl. 44–49“
    if len(nenadjeni | ponovljeni) * 5 > len(osnovni):
        return f"članovi se ne poklapaju ili se ponavljaju: {sorted(nenadjeni | ponovljeni)[:3]}"
    ista = ISTA_IZMENA.get(meta.get("id"), {})
    o["clanovi"] = {c: list(dict.fromkeys(ista.get(b, b) for b in l)) for c, l in o["clanovi"].items()}
    izmene = [g["broj"] for g in meta["sluzbeni_glasnik"][1:] if g["broj"] not in ista]
    oznaceni = {b for c in osnovni for b in o["clanovi"].get(c, [])}
    zapis = {"verzija": meta["verzija"]["zakljucno_sa"],
             "clanovi": {c: b for c in dict.fromkeys(osnovni) if (b := [x for x in o["clanovi"].get(c, []) if x in izmene])}}
    nepoznate = nenadjeni | ponovljeni | {c for c in osnovni if set(o["clanovi"].get(c, [])) - set(izmene) - {meta["sluzbeni_glasnik"][0]["broj"]}}
    if n := [c for c in dict.fromkeys(osnovni) if c in o["nejasni"] or c in nepoznate]:
        zapis["nejasni"] = n
    # npr. usklađeni iznosi poreza: PIS ih unese u član, a broj ne doda među izmene akta
    kasnije = {c: b[-1] for c in dict.fromkeys(osnovni) if (b := sorted(
        (x for x in o["clanovi"].get(c, []) if x not in izmene and _red(x) > _red(zapis["verzija"])
         and _red(x)[0] < 2100), key=_red))}
    if kasnije:
        zapis["kasnije"] = kasnije
    if n := [b for b in izmene if b not in oznaceni]:
        zapis["bez_oznake"] = n
    return zapis


def moguce_izmene(z: dict, broj: str, glasnici: list[str]) -> list[str]:
    """Brojevi glasnika koji su mogli da utiču na današnji tekst člana (`glasnici`: osnovni, pa izmene redom).
    Ostale izmene akta člana sigurno nisu dirale."""
    if broj in z.get("nejasni", []):
        return list(glasnici)
    moguci = {glasnici[0], *z["clanovi"].get(broj, []), *z.get("bez_oznake", [])}
    return [b for b in glasnici if b in moguci]


def ucitaj() -> dict:
    return json.loads(REGISTAR.read_text(encoding="utf-8"))["akti"] if REGISTAR.exists() else {}


def akti():
    for p in sorted((KOREN / "propisi").glob("**/meta.json")):
        meta = json.loads(p.read_text(encoding="utf-8"))
        if len(meta.get("sluzbeni_glasnik") or []) > 1:
            yield p.parent, meta


def proveri() -> list[str]:
    greske, registar = [], ucitaj()
    po_id = {m["id"]: (d, m) for d, m in akti()}
    for akt, z in registar.items():
        if akt not in po_id:
            greske.append(f"{akt}: nije u korpusu ili nije menjan")
            continue
        d, meta = po_id[akt]
        brojevi = {c["broj"] for c in json.loads((d / "clanovi.json").read_text(encoding="utf-8"))["clanovi"]}
        glasnici = {g["broj"] for g in meta["sluzbeni_glasnik"]}
        if visak := (set(z["clanovi"]) | set(z.get("nejasni", []))) - brojevi:
            greske.append(f"{akt}: članova nema u korpusu: {sorted(visak)[:3]}")
        if visak := {b for l in z["clanovi"].values() for b in l} - glasnici:
            greske.append(f"{akt}: brojeva nema među izmenama akta: {sorted(visak)}")
    return greske


def azuriraj(strane: Path) -> dict[str, str]:
    """Upisuje oznake za akte čija je strana u `strane` i odgovara tekstu u korpusu. Vraća preskočene i razlog."""
    registar, preskoceni = ucitaj(), {}
    for d, meta in akti():
        f = strane / f"{(meta.get('izvor') or {}).get('pis_guid')}.html"
        if not f.exists():
            continue
        telo = f.read_text(encoding="utf-8")
        if pis_tekst.html_u_tekst(telo) != (d / "izvorni.txt").read_text(encoding="utf-8"):
            z = "strana nije ista kao izvorni.txt"
        else:
            z = zapis(telo, meta, json.loads((d / "clanovi.json").read_text(encoding="utf-8")))
        if isinstance(z, str):
            preskoceni[meta["id"]] = z
            if registar.get(meta["id"], {}).get("verzija") != meta["verzija"]["zakljucno_sa"]:
                registar.pop(meta["id"], None)
        else:
            registar[meta["id"]] = z
    u_korpusu = {m["id"] for _, m in akti()}
    registar = {a: z for a, z in sorted(registar.items()) if a in u_korpusu}
    REGISTAR.write_text(json.dumps({"opis": "alati/izmene_clanova.py", "akti": registar}, ensure_ascii=False, indent=1)
                        + "\n", encoding="utf-8", newline="\n")
    return preskoceni


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("strane", nargs="?", type=Path)
    p.add_argument("--proveri", action="store_true")
    a = p.parse_args(argv)
    if a.proveri:
        greske = proveri()
        print("\n".join(greske) or f"OK: {len(ucitaj())} akata")
        return bool(greske)
    if not a.strane:
        p.error("navedi direktorijum sa stranama ili --proveri")
    preskoceni = azuriraj(a.strane)
    print(f"{len(ucitaj())} akata u registru, {len(preskoceni)} preskočeno")
    for i, r in preskoceni.items():
        print(f"  {i}: {r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
