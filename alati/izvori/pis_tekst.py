#!/usr/bin/env python3
"""Tekst propisa iz PIS-a (zvanični izvor) → `izvorni.txt` u korpusu.

PIS (`reg.pravno-informacioni-sistem.rs`, `viewAct/{guid}`) vraća HTML
prečišćenog teksta na ćirilici. Ovaj alat ga pretvara u čist tekst: jedan
pasus (`<p>`, a van njega `<div>`, `<li>`, `<td>`) po liniji, bez oznaka i bez napomena o izmenama
(`hide-change`, npr. „*Službeni glasnik RS, broj 47/2026“). Naslovima
članova (klase `bold`/`italik`) skida se završna tačka, jer `ingest.py`
naslove prepoznaje po tome što se ne završavaju interpunkcijom. Pismo se ne
menja: `izvorni.txt` je ćirilični tekst kakav je u PIS-u, a latinicu za
`tekst.md` i `clanovi.json` pravi `alati/ingest.py`.

Upotreba:
    # preuzimanje (1 zahtev na 5 s, keš u ../SerbianLaw-kes) i upis u korpus
    python alati/izvori/pis_tekst.py preuzmi <guid> <direktorijum_propisa>
    # samo konverzija već preuzetog HTML-a
    python alati/izvori/pis_tekst.py konvertuj <akt.html> <izvorni.txt>

`preuzmi` upisuje `izvorni.txt` i ažurira `meta.json`: `izvor` (URL, datum,
SHA-256), `sluzbeni_glasnik` (postojeći opisi i datumi se čuvaju, novi brojevi
iz PIS-a se dodaju) i `verzija`. Za nov akt pravi kostur `meta.json`; `id`,
`opis` i `datum_objave` dopuni ručno. Posle toga pokreni `alati/ingest.py`.
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import sys
import time
from pathlib import Path

P_RE = re.compile(r"<p\b([^>]*)>|</p\s*>", re.I)
TAG_RE = re.compile(r"<[^>]+>")
# oznaka bez „>“: „<span title=""133 од 6. новембра 2020</p>“
NEZATVORENA_OZNAKA_RE = re.compile(r"<(?:span|font|img|a|b|i|sup|sub)\b[^<>]*(?=<|$)", re.I)
# prekucan stil iza kog odmah ide tekst: „<p style="…; -webkit-text-stroke-width(1) петља „Трупале” …“
PREKINUT_STIL_RE = re.compile(r"""(style="[^"<>]*-webkit-text-stroke-width)(?=[^\s:;"'<>])""", re.I)
SAKRIVENO_RE = re.compile(r'<span[^>]*class="[^"]*hide-change[^"]*"[^>]*>.*?</span>', re.S | re.I)
# `hide-change` je oznaka napomena o izmeni, ali PIS njome ponegde greškom sakrije i važeću odredbu
# (Pravilnik o PDV-u, čl. 249): duži sakriven tekst koji ne liči na napomenu ostaje u tekstu
SAKRIVENA_NAPOMENA_RE = re.compile(r"лужбени|Брисан|Престал|[Вв]иди")
SAKRIVENO_NAJVISE = 40  # znakova


def je_sakrivena_odredba(tekst: str) -> bool:
    """Rečenica ili tačka; sakriven naslov brisanog člana („4.2. Промена намене …“) nema interpunkciju na kraju."""
    return (len(re.sub(r"[\W_]+", "", tekst)) > SAKRIVENO_NAJVISE and tekst.rstrip(" *\xa0\r\n\t").endswith((".", ";", ":", ","))
            and not SAKRIVENA_NAPOMENA_RE.search(tekst))


def _bez_sakrivenog(sadrzaj: str) -> str:
    return SAKRIVENO_RE.sub(
        lambda m: m.group(0) if je_sakrivena_odredba(html.unescape(TAG_RE.sub("", m.group(0)))) else "", sadrzaj)


# napomena o izmeni ispod izmenjene odredbe; nije deo teksta propisa
NAPOMENA_IZMENE_RE = re.compile(r"^\*\s*[„\"]?Службени гласник")
SAMO_BROJ_GLASNIKA_RE = re.compile(r"[\d/\-–,.*()\sиi]*")
NASLOV_KLASA_RE = re.compile(r'class="\s*(bold|italik|v2-bold-1|v2-italik-1)\s*"', re.I)
OZNAKA_PRECISCENOG = re.compile(r'class="\s*redakcijskipreciscentekst', re.I)


# van <p>: neki akti (ili samo njihov potpis ili prilog) imaju tekst neposredno u <div>, <li>, <td> …
NEVIDLJIVO_RE = re.compile(r"<(style|script|head|title)\b.*?</\1\s*>|<!--.*?-->|<!DOCTYPE[^>]*>", re.S | re.I)
BLOK_RE = re.compile(r"</?(?:div|li|ul|ol|table|tr|td|th|h[1-6]|br|hr|body)\b[^>]*>", re.I)


# blok-element zatvara započet pasus (kao u pregledaču); <br> je prelom reda unutar pasusa
BLOK_U_PASUSU_RE = re.compile(r"</?(?:div|li|ul|ol|table|tr|td|th|h[1-6]|hr|body)\b[^>]*>", re.I)


def _atribut_kao_tekst(m: re.Match) -> str:
    """Sadržaj nezatvorene oznake koji nije atribut („title=""133 од …“) je tekst stranice."""
    return re.sub(r"""^<\w+|\s[\w:-]+\s*=\s*(?:"[^"]*"|'[^']*')""", "", m.group(0))


def popravi_oznake(telo: str) -> str:
    """Neispravne oznake u kojima bi se izgubio tekst akta; isto čitaju konvertor i provera potpunosti."""
    return NEZATVORENA_OZNAKA_RE.sub(_atribut_kao_tekst, PREKINUT_STIL_RE.sub(r'\1">', telo))


def _pasusi(telo: str):
    """(atributi, sadržaj) redom kojim stoje u dokumentu: <p> pasusi, a između njih tekst van <p>
    podeljen po blok-elementima (atributi su tada prazni). Nov <p> zatvara prethodni i kad mu fali
    </p>: stariji akti imaju „<p class="clan" /> Члан 3.<p /> …“, pa bi se inače spojili u jedan red."""
    telo = popravi_oznake(NEVIDLJIVO_RE.sub("", telo))
    kraj, atributi = 0, None
    for m in [*P_RE.finditer(telo), None]:
        deo = telo[kraj:m.start() if m else len(telo)]
        if atributi is None:
            yield from _van_pasusa(deo)
        else:
            u_pasusu = BLOK_U_PASUSU_RE.split(deo, maxsplit=1)
            yield atributi, u_pasusu[0]
            if len(u_pasusu) > 1:
                yield from _van_pasusa(u_pasusu[1])
        if m:
            kraj, atributi = m.end(), m.group(1)


def _van_pasusa(izmedju: str):
    if not TAG_RE.sub("", izmedju).strip():
        return
    for blok in BLOK_RE.split(_bez_sakrivenog(izmedju)):
        if TAG_RE.sub("", blok).strip():
            yield "", blok


def html_u_tekst(telo: str) -> str:
    redovi = []
    for atributi, sadrzaj in _pasusi(telo):
        if OZNAKA_PRECISCENOG.search(sadrzaj) or OZNAKA_PRECISCENOG.search(atributi):
            continue  # oznaka „Redakcijski prečišćen tekst“ ide u meta.json
        imao_napomenu = bool(SAKRIVENO_RE.search(sadrzaj))
        sadrzaj = _bez_sakrivenog(sadrzaj)
        sadrzaj = re.sub(r"<br\s*/?>", " ", sadrzaj, flags=re.I)
        t = html.unescape(TAG_RE.sub("", sadrzaj)).replace(" ", " ")
        t = re.sub(r"\s+", " ", t).strip()
        if t == "Редакцијски пречишћен текст":
            continue  # ista oznaka bez klase (tekst van <p>)
        if NASLOV_KLASA_RE.search(atributi) and t.endswith(".") and not t.endswith(".."):
            t = t[:-1]  # retki naslovi članova sa tačkom na kraju (npr. „Sastav Ustavnog suda.“)
        if imao_napomenu and SAMO_BROJ_GLASNIKA_RE.fullmatch(t):
            continue  # ostatak napomene o izmeni (broj glasnika van <span>-a), npr. „47/2026“
        if t and not NAPOMENA_IZMENE_RE.match(t):
            redovi.append(t)
    return "\n".join(redovi) + "\n"


def konvertuj(ulaz: Path, izlaz: Path) -> str:
    tekst = html_u_tekst(ulaz.read_text(encoding="utf-8"))
    izlaz.write_text(tekst, encoding="utf-8", newline="\n")
    return tekst


def preuzmi(guid: str, dst: Path) -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from mreza import Klijent  # noqa: E402
    from pis import PODRAZUMEVANI_KES, PORTAL, REG, json_ili_greska, latinica, slug, upisi_atomicno  # noqa: E402

    k = Klijent(PODRAZUMEVANI_KES)
    pogled = json_ili_greska(k, REG + f"GetLawActViewByGuid?guid={guid}")
    eli = json_ili_greska(k, REG + f"GetEliInfoByGuid?guid={guid}")
    url_teksta = REG + f"viewAct/{guid}?lawActId={pogled['id']}"
    odg = k.get(url_teksta)
    if odg.status != 200:
        raise SystemExit(f"HTTP {odg.status} za {url_teksta}")
    tekst = html_u_tekst(odg.tekst())
    izv = dst / "izvorni.txt"
    upisi_atomicno(izv, tekst)

    meta_p = dst / "meta.json"
    meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.exists() else {}
    glasnici = [x["name"].split(":")[-1].strip() for x in reversed(pogled.get("links") or [])]
    if not meta:
        # kostur za nov akt; „id“ i „vrsta“ proveri i skrati ručno (npr. „zinp“)
        naziv = latinica(pogled.get("baseTitle") or "")
        meta = {"id": slug(naziv), "naziv": naziv, "vrsta": slug(naziv.split()[0]) if naziv else None,
                "status": "važeći"}
    # istorija objava: postojeći unosi (opis, datum) se čuvaju, novi brojevi iz PIS-a se dodaju
    postojeci = {g["broj"]: g for g in meta.get("sluzbeni_glasnik", [])}
    meta["sluzbeni_glasnik"] = [postojeci.get(b, {"broj": b, "opis": None, "datum_objave": None})
                                for b in glasnici] or meta.get("sluzbeni_glasnik", [])
    if meta["sluzbeni_glasnik"]:
        meta["verzija"] = {"zakljucno_sa": meta["sluzbeni_glasnik"][-1]["broj"],
                           "vrsta_teksta": "redakcijski prečišćen tekst (PIS, nezvanični)"}
    meta["izvor"] = {
        "naziv": "Pravno-informacioni sistem Republike Srbije (PIS)",
        "url": f"{PORTAL}reg/viewAct/{guid}",
        "url_teksta": url_teksta,
        "pis_guid": guid,
        "pis_id": pogled["id"],
        "verzija_guid": pogled.get("versionGuid"),
        "eli": ("/" + eli["eliLink"].removesuffix("/reg")) if eli.get("hasEli") and eli.get("eliLink") else None,
        "glasnici_u_pis": glasnici,
        "preuzeto": time.strftime("%Y-%m-%d"),
        "pismo_izvornog": "ćirilica (latinica u tekst.md i clanovi.json je transliteracija)",
        "sha256_izvorni_txt": hashlib.sha256(izv.read_bytes()).hexdigest(),
        "napomena": ("Redakcijski prečišćen tekst iz PIS-a. Merodavan je tekst objavljen "
                     "u Službenom glasniku RS."),
    }
    upisi_atomicno(meta_p, json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
    print(f"{dst}: {len(tekst.splitlines())} redova iz PIS-a")


def main(argv: list[str]) -> int:
    if len(argv) == 3 and argv[0] == "preuzmi":
        preuzmi(argv[1], Path(argv[2]))
    elif len(argv) == 3 and argv[0] == "konvertuj":
        konvertuj(Path(argv[1]), Path(argv[2]))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
