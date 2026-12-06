#!/usr/bin/env python3
"""Tekst iz PDF-ova PIS-a (akti koji postoje samo kao PDF).

PIS za ove akte daje ceo broj službenog glasila (SFRJ, SRJ, SCG, RS …), pa više
akata deli isti PDF. Zato se tekst izvlači jednom po jedinstvenom PDF-u
(SHA-256), u `<keš>/pis/pdf-tekst/<sha256>.json`, strana po strana:

- strana sa tekstualnim slojem: tekst iz PDF-a (PyMuPDF). Stari fontovi
  „Službenog lista“ (`SLTimesCir`, `SlTimesLat` …) kodiraju naša slova kao
  Latin-1 znake (Æ = Ž, ç = nj, å = č, ñ = ć, ã = š, œ = đ, ÿ = lj, õ = dž), pa
  se tekst u tim fontovima prevodi nazad; ostali fontovi se ne diraju;
- strana bez teksta (sken): OCR lokalnim Tesseract-om (`srp+srp_latn`,
  300 dpi), više strana paralelno, sa niskim prioritetom procesa.

Ništa ne ide na mrežu i ne koristi AI servise. Prekid je bezbedan: već
obrađeni PDF-ovi se preskaču.

Upotreba:
    python alati/izvori/pdf_tekst.py [--kes PUTANJA] [--radnika 3] [--ogranicenje N]

Potrebno: `pip install pymupdf`, Tesseract 5 i `srp`/`srp_latn` traineddata
(putanja: `--tessdata` ili `<keš>/tessdata`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pis import PODRAZUMEVANI_KES, REGISTAR, log, ucitaj_jsonl, upisi_atomicno  # noqa: E402
import budan  # noqa: E402
import pis  # noqa: E402

VERZIJA = 2  # povećati kad se promeni izvlačenje, da se PDF-ovi obrade ponovo (OCR strane se ne ponavljaju)

# Latin-1 znaci u starim fontovima Službenog lista → slova (latinica)
_SL = {"æ": "ž", "Æ": "Ž", "ç": "nj", "Ç": "NJ", "å": "č", "Å": "Č", "ñ": "ć", "Ñ": "Ć",
       "ã": "š", "Ã": "Š", "œ": "đ", "Œ": "Đ", "ÿ": "lj", "Ÿ": "LJ", "õ": "dž", "Õ": "DŽ"}
# ruska transliteracija u fontu SLTimesRus (ë = й, ê = ь, ì = ы …), uz _SL
_RUS = {**_SL, "ë": "j", "Ë": "J", "ê": "'", "Ê": "'", "ì": "y", "Ì": "Y"}
# 7-bitni „YU“ kod u fontovima Službenog glasnika RS (CirDutchBeli, MyriadCir…): ćirilica
# zapisana ASCII znacima (| = đ, w = nj, q = lj, x = dž, { = š, ~ = č, } = ć, ` = ž);
# latinični fontovi iste porodice (LDutchBeli …) koriste samo znake za č, ć, đ, š, ž
_YU_LAT = {"|": "đ", "\\": "Đ", "{": "š", "[": "Š", "~": "č", "^": "Č", "}": "ć", "]": "Ć",
           "`": "ž", "@": "Ž"}
_YU_CIR = {**_YU_LAT, "w": "nj", "W": "Nj", "q": "lj", "Q": "Lj", "x": "dž", "X": "Dž"}
FONT_SL_RE = re.compile(r"^S[Ll]\w*(Cir|Lat)", re.I)
FONT_RUS_RE = re.compile(r"^S[Ll]TimesRus", re.I)
FONT_YU_CIR_RE = re.compile(r"^(Cir|MyriadCir)")
FONT_YU_LAT_RE = re.compile(r"^L(Dutch|Helvetika)")
YU_LAT_ZNAK_RE = re.compile(r"(?<=[A-Za-z])[|\\{\[~^}\]`@]|[|\\{\[~^}\]`@](?=[a-z])")
PODSKUP_RE = re.compile(r"^[A-Z]{6}\+")
MIN_ZNAKOVA = 30  # strana sa manje teksta (a sa slikom) ide na OCR


def popravi_font(tekst: str, font: str) -> str:
    font = PODSKUP_RE.sub("", font)
    if FONT_YU_LAT_RE.match(font):  # samo znak uz slovo: [1], e-mail@ i sl. ostaju
        return YU_LAT_ZNAK_RE.sub(lambda m: _YU_LAT[m.group()], tekst)
    mapa = (_RUS if FONT_RUS_RE.match(font) else _SL if FONT_SL_RE.match(font)
            else _YU_CIR if FONT_YU_CIR_RE.match(font) else None)
    if not mapa:
        return tekst
    return "".join(mapa.get(c, c) for c in tekst)


def tekst_strane(strana) -> tuple[str, bool]:
    """Tekst strane sa popravljenim starim fontovima; drugi podatak kaže
    da li je neki font popravljan."""
    redovi, popravljeno = [], False
    for blok in strana.get_text("dict")["blocks"]:
        for linija in blok.get("lines", []):
            delovi = []
            for s in linija["spans"]:
                t = popravi_font(s["text"], s["font"])
                popravljeno |= t != s["text"]
                delovi.append(t)
            redovi.append("".join(delovi))
        redovi.append("")
    return "\n".join(redovi).strip(), popravljeno


class Ocr:
    def __init__(self, tessdata: Path, jezici: str = "srp+srp_latn"):
        self.exe = shutil.which("tesseract") or r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        if not Path(self.exe).exists() and not shutil.which("tesseract"):
            sys.exit("Nije pronađen Tesseract (https://github.com/UB-Mannheim/tesseract).")
        # jedna nit po procesu: paralelizam ide preko više procesa (brže od OpenMP-a u Tesseract-u)
        self.env = {**os.environ, "TESSDATA_PREFIX": str(tessdata), "OMP_THREAD_LIMIT": "1"}
        self.jezici = jezici
        # nizak prioritet; CREATE_NO_WINDOW: iz pythonw.exe (zakazani zadatak) bi svaki poziv
        # konzolnog tesseract.exe inače otvorio novi prozor terminala i oteo fokus
        self.prioritet = (getattr(subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0)
                          | getattr(subprocess, "CREATE_NO_WINDOW", 0))

    def __call__(self, png: bytes) -> str:
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "s.png"
            f.write_bytes(png)
            r = subprocess.run([self.exe, str(f), "stdout", "-l", self.jezici, "--psm", "3"],
                               capture_output=True, env=self.env, creationflags=self.prioritet)
            if r.returncode != 0:
                raise RuntimeError(r.stderr.decode("utf-8", "replace")[-300:])
            return r.stdout.decode("utf-8", "replace").strip()


def obradi_pdf(putanja: Path, ocr: Ocr, radnika: int, ranije: dict | None = None) -> dict:
    import pymupdf
    doc = pymupdf.open(putanja)
    strane, za_ocr = [], []
    for i, s in enumerate(doc):
        t, popr = tekst_strane(s)
        if len(t) < MIN_ZNAKOVA and s.get_images():
            za_ocr.append(i)
            strane.append({"br": i + 1, "metod": "ocr", "tekst": None})
        else:
            strane.append({"br": i + 1, "metod": "tekst-popravljen-font" if popr else "tekst", "tekst": t})
    # OCR iz ranije verzije se zadržava (menja se samo tekstualni sloj)
    if ranije and ranije.get("strana") == len(doc):
        for i in list(za_ocr):
            st = ranije["strane"][i]
            if st.get("metod") == "ocr" and st.get("tekst") is not None:
                strane[i]["tekst"] = st["tekst"]
                za_ocr.remove(i)
    if za_ocr:
        slike = [doc[i].get_pixmap(dpi=300, colorspace=pymupdf.csGRAY).tobytes("png") for i in za_ocr]
        with ThreadPoolExecutor(max_workers=radnika) as ex:
            for i, t in zip(za_ocr, ex.map(ocr, slike)):
                strane[i]["tekst"] = t
    return {"verzija": VERZIJA, "strana": len(doc),
            "ocr_strana": sum(1 for s in strane if s["metod"] == "ocr"), "strane": strane}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kes", type=Path, default=Path(os.environ.get("SERBIANLAW_KES", PODRAZUMEVANI_KES)))
    ap.add_argument("--tessdata", type=Path)
    ap.add_argument("--radnika", type=int, default=6, help="OCR strana istovremeno")
    ap.add_argument("--ogranicenje", type=int)
    ap.add_argument("--prati", action="store_true",
                    help="ponavljaj na 10 min dok preuzimanje PDF-ova (pis.py) traje, pa završi")
    ap.add_argument("--log", type=Path)
    a = ap.parse_args(argv)
    if a.log:
        pis.LOG_FAJL = a.log
    # tessdata_fast: ~15x brže od tessdata_best uz skoro isti kvalitet na skenovima glasnika
    ocr = Ocr(a.tessdata or a.kes / "tessdata-fast")
    izlaz = a.kes / "pis" / "pdf-tekst"
    izlaz.mkdir(parents=True, exist_ok=True)
    budan.drzi_budnim()
    try:
        while True:
            novih = prolaz(a, ocr, izlaz)
            if not a.prati or (novih == 0 and not preuzimanje_pdf_traje(a.kes)):
                return 0
            time.sleep(600)
    finally:
        budan.pusti()


def preuzimanje_pdf_traje(kes: Path) -> bool:
    """Da li ima PDF-ova iz popisa koji još nisu preuzeti (niti su završili kao greška)."""
    ocekivani = {a["reg_id"] for a in pis.pdf_akti(pis.ucitaj_popis())}
    neuspeli = {g["reg_id"] for g in ucitaj_jsonl(REGISTAR / "pis" / "greske-pdf.jsonl")}
    preuzeti = {int(f.stem) for f in (kes / "pis" / "pdf").glob("*.pdf")}
    return bool(ocekivani - preuzeti - neuspeli)


def prolaz(a, ocr: Ocr, izlaz: Path) -> int:
    # redosled kao u pdf.jsonl (zakoni prvo); jedan posao po jedinstvenom PDF-u
    redosled, vidjeni = [], set()
    for u in ucitaj_jsonl(REGISTAR / "pis" / "pdf.jsonl"):
        rid = u["izvori"]["pis"]["reg_id"]
        f = a.kes / "pis" / "pdf" / f"{rid}.pdf"
        if f.exists() and f not in vidjeni:
            vidjeni.add(f)
            redosled.append(f)
    if a.ogranicenje:
        redosled = redosled[:a.ogranicenje]

    gotovo = ocr_ukupno = 0
    t0 = time.time()
    shas_vidjeni = set()
    for n, f in enumerate(redosled, 1):
        sha = hashlib.sha256(f.read_bytes()).hexdigest()
        cilj = izlaz / f"{sha}.json"
        if sha in shas_vidjeni:
            continue
        shas_vidjeni.add(sha)
        ranije = json.loads(cilj.read_text("utf-8")) if cilj.exists() else None
        if ranije and ranije.get("verzija") == VERZIJA:
            continue
        try:
            r = obradi_pdf(f, ocr, a.radnika, ranije)
        except Exception as e:  # oštećen PDF i sl.: zabeleži i nastavi
            log(f"  ! {f.name}: {e!r}")
            continue
        r["sha256"] = sha
        upisi_atomicno(cilj, json.dumps(r, ensure_ascii=False))
        gotovo += 1
        ocr_ukupno += r["ocr_strana"]
        log(f"  [{n}/{len(redosled)}] {f.name}: {r['strana']} str., OCR {r['ocr_strana']} "
            f"({time.time() - t0:.0f} s ukupno)")
    log(f"pdf-tekst: obrađeno {gotovo} novih PDF-ova, OCR {ocr_ukupno} strana")
    return gotovo


if __name__ == "__main__":
    sys.exit(main())
