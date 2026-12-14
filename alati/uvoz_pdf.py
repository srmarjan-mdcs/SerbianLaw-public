#!/usr/bin/env python3
"""Uvoz akata koje PIS daje samo kao PDF u korpus `propisi/`.

Ulaz: `registar/pis/pdf.jsonl` i rezultat `alati/izvori/pdf_akt.py` u kešu
(`<keš>/pis/pdf-akti/izvestaj.jsonl` i `<id>/izvorni.txt`). Uvoze se samo akti
čiji je naslov nađen pouzdano (`ishod: nadjen`); sumnjivi i nenađeni (uglavnom
loši skenovi iz 1950-ih i 1960-ih) ostaju samo kao PDF u registru.

Akti idu u `propisi/zakoni/<oblast>/<id>/` (zakoni i zakonici) ili
`propisi/ostali/<oblast>/<id>/` (uredbe, odluke, sporazumi …), sa
`izvorni.txt`, `meta.json` i izlazom `ingest.py`. Iste provere kao u
`alati/uvoz_zakona.py`: akt bez članova ili sa ponovljenim brojevima članova
(tipično ugovor sa sopstvenim „Član 1, 2 …“ unutar zakona o potvrđivanju) se
izostavlja, ostali problemi idu u `meta.json` kao `problem`.

Tekst nije prečišćen: to je tekst objavljen u glasilu, iz tekstualnog sloja
PDF-a ili OCR-a, pa može imati greške u pojedinim slovima.

Upotreba:
    python alati/uvoz_pdf.py [--kes <dir>] [--izvestaj <json>] [--samo <id>]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
sys.path.insert(0, str(ROOT / "alati" / "izvori"))
import ingest  # noqa: E402
import uvoz_zakona as uz  # noqa: E402
from pis import latinica  # noqa: E402

PROPISI = ROOT / "propisi"
BROJ_RE = re.compile(r"(\d+)\s*/\s*(\d{4})")


def glasnici(r: dict) -> list[dict]:
    """PIS za PDF akte daje naziv glasila kao prvu stavku, pa brojeve
    („број 9/1991-3“: broj/godina, iza crte redni broj ili strana)."""
    naziv = None
    out = []
    for g in r.get("glasnik") or []:
        t = re.sub(r"\s+", " ", latinica(g.get("broj") or "")).strip()
        m = BROJ_RE.search(t)
        if not m:
            naziv = naziv or t
            continue
        out.append({"broj": f"{m.group(1)}/{m.group(2)}", "oznaka_u_pis": t,
                    "opis": None, "datum_objave": None})
    if out:
        out[0]["opis"] = "osnovni tekst"
    for g in out:
        g["glasilo"] = naziv
    return out


def odrediste(r: dict) -> Path:
    koren = "zakoni" if r["vrsta"] in uz.VRSTE else "ostali"
    oblast = uz.oblast_slug(r) if r.get("oblast") else "bez-oblasti"
    return PROPISI / koren / oblast / r["id"]


def napravi_meta(r: dict, izv: Path, gl: list[dict], probl: list[dict]) -> dict:
    pis = r["izvori"]["pis"]
    meta = {
        "id": r["id"],
        "naziv": r["naziv_lat"],
        "vrsta": r["vrsta"],
        "donosilac": None,
        "oblast": [re.sub(r"\s+", " ", latinica(x)).strip() for x in r.get("oblast") or []],
        "status": r["status"],
        "sluzbeni_glasnik": gl,
        "verzija": {"zakljucno_sa": gl[-1]["broj"] if gl else None,
                    "vrsta_teksta": "tekst objavljen u glasilu, izvučen iz PDF-a (delom OCR), nije prečišćen"},
        "izvor": {
            "naziv": "Pravno-informacioni sistem Republike Srbije (PIS), PDF broja glasila",
            "url": pis["url"],
            "url_pdf": pis["pdf"],
            "pis_reg_id": pis["reg_id"],
            "pdf_sha256": pis.get("sha256"),
            "eli": r.get("eli"),
            "preuzeto": date.fromtimestamp(izv.stat().st_mtime).isoformat(),
            "pismo_izvornog": "latinica (ćirilica iz PDF-a i OCR-a je transliterisana)",
            "sha256_izvorni_txt": hashlib.sha256(izv.read_bytes()).hexdigest(),
            "napomena": ("Tekst izdvojen iz broja službenog glasila (PDF) i, za skenirane strane, "
                         "prepoznat OCR-om; moguće su greške u pojedinim slovima. Merodavan je "
                         "tekst objavljen u službenom glasilu."),
        },
        "uvoz": {
            "alat": "alati/uvoz_pdf.py",
            "izvor_metapodataka": "registar/pis/pdf.jsonl",
            "izvor_teksta": "alati/izvori/pdf_tekst.py + alati/izvori/pdf_akt.py",
            "nedostaje": ["donosilac"] + [f"sluzbeni_glasnik[{g['broj']}].datum_objave" for g in gl],
        },
    }
    if probl:
        meta["problem"] = probl
    return meta


def moj(dst: Path) -> bool:
    """Da li je direktorijum napravio ovaj alat (sme da se menja i briše)."""
    m = dst / "meta.json"
    return m.exists() and json.loads(m.read_text(encoding="utf-8")).get("uvoz", {}).get("alat") == "alati/uvoz_pdf.py"


def izostavi(dst: Path, probl: list[dict]) -> tuple[str, list[dict], Path]:
    if moj(dst):  # samo ostatak ranijeg uvoza ovog alata, nikad akt iz drugog izvora
        shutil.rmtree(dst)
    return "izostavljen", probl, dst


def uvezi(r: dict, akti_dir: Path) -> tuple[str, list[dict], Path]:
    dst = odrediste(r)
    if dst.exists() and not moj(dst):
        # isti id već postoji u korpusu iz prečišćenog teksta (HTML): taj ima prednost
        return "izostavljen", [{"kod": "postoji_u_korpusu", "opis": f"{dst.relative_to(ROOT).as_posix()} je iz drugog izvora"}], dst
    src = akti_dir / r["id"] / "izvorni.txt"
    if not src.exists():
        return izostavi(dst, [{"kod": "nema_teksta", "opis": "pdf_akt.py nije izdvojio tekst"}])
    tekst = src.read_text(encoding="utf-8")
    try:
        doc = ingest.parse(tekst)
    except StopIteration:
        return izostavi(dst, [{"kod": "nema_clanova", "opis": f"ingest ne nalazi nijedan član ({len(tekst)} znakova)"}])
    gl = glasnici(r)
    if not gl:
        return izostavi(dst, [{"kod": "nema_glasnika", "opis": "registar nema broj glasila"}])
    # glasnik iz zaglavlja prečišćenog teksta ne postoji u PDF-u: porede se samo članovi i dužina
    probl = [p for p in uz.problemi(doc, tekst, [g["broj"] for g in gl])
             if p["kod"] not in ("glasnik_nije_u_zaglavlju", "glasnik_razlika")]
    if any(p["kod"] in uz.IZOSTAVLJA_SE for p in probl):
        return izostavi(dst, probl)
    dst.mkdir(parents=True, exist_ok=True)
    izv = dst / "izvorni.txt"
    izv.write_text(tekst, encoding="utf-8", newline="\n")
    meta = napravi_meta(r, src, gl, probl)
    (dst / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8", newline="\n")
    ingest.obradi(izv, dst)
    return ("problem" if probl else "cist"), probl, dst


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--kes", type=Path, default=uz.PODRAZUMEVANI_KES)
    ap.add_argument("--samo", action="append")
    ap.add_argument("--izvestaj", type=Path)
    a = ap.parse_args(argv)
    akti_dir = a.kes / "pis" / "pdf-akti"
    ishod_pdf = {json.loads(x)["id"]: json.loads(x)["ishod"]
                 for x in (akti_dir / "izvestaj.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()}
    redovi = [json.loads(x) for x in (ROOT / "registar" / "pis" / "pdf.jsonl").read_text(encoding="utf-8").splitlines()
              if x.strip()]
    redovi = [r for r in redovi if ishod_pdf.get(r["id"]) == "nadjen"]
    if a.samo:
        redovi = [r for r in redovi if r["id"] in a.samo]

    ishodi, kategorije, zbir = {}, defaultdict(list), defaultdict(int)
    for n, r in enumerate(sorted(redovi, key=lambda r: r["id"]), 1):
        ishod, probl, dst = uvezi(r, akti_dir)
        zbir[ishod] += 1
        ishodi[r["id"]] = {"ishod": ishod, "direktorijum": dst.relative_to(ROOT).as_posix(), "problem": probl}
        for p in probl:
            kategorije[p["kod"]].append(r["id"])
        if n % 500 == 0:
            print(f"{n}/{len(redovi)}", flush=True)
    print(f"uvezeno čisto: {zbir['cist']}, sa problemom: {zbir['problem']}, izostavljeno: {zbir['izostavljen']}")
    for k, v in sorted(kategorije.items()):
        print(f"  {k}: {len(v)}")
    if a.izvestaj:
        a.izvestaj.parent.mkdir(parents=True, exist_ok=True)
        a.izvestaj.write_text(json.dumps({"zbir": zbir, "kategorije": kategorije, "akti": ishodi},
                                         ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
