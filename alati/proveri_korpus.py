#!/usr/bin/env python3
"""Provera integriteta kanonskog korpusa (`propisi/`).

Proverava:
  1. `sha256_izvorni_txt` u `meta.json` odgovara stvarnom SHA-256 fajla `izvorni.txt`;
  2. `sluzbeni_glasnik` i `verzija.zakljucno_sa` u `meta.json` su usklađeni sa `clanovi.json`
     (osim ako je neslaganje označeno u `meta.json` → `problem`, tada je upozorenje);
  3. Svi `id` identifikatori u `clanovi.json` (članovi, stavovi, tačke) su jedinstveni;
  4. Sva HTML sidra `<a id="...">` u `tekst.md` su jedinstvena;
  5. Nema upućivanja na nepostojeći domen `pravno-informacioni-sistem.gov.rs`;
  6. Pokrivenost: svaki zakon iz `registar/akti.jsonl` sa tekstom (pokrivenost `tekst`)
     postoji u `propisi/` ili je u `registar/izostavljeni-akti.json` sa razlogom, a akt
     sa tog spiska nije istovremeno i u `propisi/`.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ANCHOR_RE = re.compile(r'<a\s+id="([^"]+)"')
# akti uvezeni sa ovom oznakom u meta.json („problem“) imaju glasnike iz registra, ne iz zaglavlja teksta
GLASNIK_OZNAKE = {"glasnik_nije_u_zaglavlju", "glasnik_razlika"}
VRSTE_ZAKONA = {"ustav", "ustavni_zakon", "zakon", "zakonik"}


def proveri_pokrivenost(koren: Path, u_korpusu: set[str]) -> list[str]:
    """Zakoni iz registra sa tekstom koji nisu ni u propisi/ ni na spisku izostavljenih.
    `u_korpusu`: id-jevi i PIS guid-ovi akata u propisi/ (pilot akti imaju kratak id, npr. „zinp“)."""
    reg = koren / "registar" / "akti.jsonl"
    izost_f = koren / "registar" / "izostavljeni-akti.json"
    if not reg.exists():
        return []
    izostavljeni = json.loads(izost_f.read_text(encoding="utf-8")) if izost_f.exists() else {}
    greske = []
    for red in reg.read_text(encoding="utf-8").splitlines():
        if not red.strip():
            continue
        a = json.loads(red)
        if a.get("vrsta") not in VRSTE_ZAKONA or a.get("pokrivenost") != "tekst":
            continue
        guid = ((a.get("izvori") or {}).get("pis") or {}).get("guid")
        if a["id"] not in u_korpusu and guid not in u_korpusu and a["id"] not in izostavljeni:
            greske.append(f"pokrivenost: {a['id']} ({a['vrsta']}) ima tekst u registru, a nema ga u propisi/ "
                          "ni u registar/izostavljeni-akti.json (pokreni alati/uvoz_zakona.py)")
    for id_ in sorted(set(izostavljeni) & u_korpusu):
        greske.append(f"pokrivenost: {id_} je u propisi/, a i na spisku izostavljenih (registar/izostavljeni-akti.json)")
    return greske


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    meta_files = sorted((ROOT / "propisi").glob("**/meta.json"))
    if not meta_files:
        print("GREŠKA: nije pronađen nijedan propis u propisi/")
        return 1

    for meta_path in meta_files:
        d = meta_path.parent
        rel = str(d.relative_to(ROOT))
        meta_raw = meta_path.read_text(encoding="utf-8")
        meta = json.loads(meta_raw)

        if "pravno-informacioni-sistem.gov.rs" in meta_raw:
            errors.append(f"{rel}/meta.json: nepostojeći domen .gov.rs (treba .rs)")

        izv_path = d / "izvorni.txt"
        # git na Windows-u (core.autocrlf) menja LF u CRLF pri checkout-u; heš je nad LF tekstom
        actual_sha = hashlib.sha256(izv_path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        expected_sha = meta.get("izvor", {}).get("sha256_izvorni_txt")
        if actual_sha != expected_sha:
            errors.append(f"{rel}: sha256_izvorni_txt {expected_sha} != stvarni {actual_sha}")

        cl = json.loads((d / "clanovi.json").read_text(encoding="utf-8"))
        meta_gl = [g["broj"] for g in meta["sluzbeni_glasnik"]]
        oznaceno = {p.get("kod") for p in meta.get("problem", [])} & GLASNIK_OZNAKE
        if cl.get("sluzbeni_glasnik") != meta_gl and oznaceno:
            warnings.append(f"{rel}: {', '.join(sorted(oznaceno))} (označeno u meta.json)")
        elif cl.get("sluzbeni_glasnik") != meta_gl:
            errors.append(f"{rel}: sluzbeni_glasnik u clanovi.json ({cl.get('sluzbeni_glasnik')}) != meta.json ({meta_gl})")
        if not meta_gl or meta["verzija"]["zakljucno_sa"] != meta_gl[-1]:
            errors.append(f"{rel}: verzija.zakljucno_sa ({meta['verzija']['zakljucno_sa']}) != poslednji glasnik ({meta_gl[-1] if meta_gl else None})")
        if cl.get("verzija") != meta["verzija"]["zakljucno_sa"]:
            errors.append(f"{rel}: verzija u clanovi.json ({cl.get('verzija')}) != meta.json ({meta['verzija']['zakljucno_sa']})")

        ids: list[str] = []
        for c in cl["clanovi"]:
            ids.append(c["id"])
            for st in c["stavovi"]:
                ids.append(st["id"])
                for t in st["tacke"]:
                    ids.append(t["id"])
                    for pt in t.get("podtacke", []):
                        ids.append(pt["id"])
        dup_ids = [k for k, v in Counter(ids).items() if v > 1]
        if dup_ids:
            errors.append(f"{rel}/clanovi.json: duplirani ID-jevi ({len(dup_ids)}): {dup_ids[:5]}")

        md_text = (d / "tekst.md").read_text(encoding="utf-8")
        anchors = ANCHOR_RE.findall(md_text)
        dup_anchors = [k for k, v in Counter(anchors).items() if v > 1]
        if dup_anchors:
            errors.append(f"{rel}/tekst.md: duplirana HTML sidra ({len(dup_anchors)}): {dup_anchors[:5]}")

    u_korpusu: set[str] = set()
    for m in meta_files:
        meta = json.loads(m.read_text(encoding="utf-8"))
        u_korpusu |= {meta["id"], m.parent.name, (meta.get("izvor") or {}).get("pis_guid")} - {None}
    errors += proveri_pokrivenost(ROOT, u_korpusu)

    for e in errors:
        print("GREŠKA", e)
    if warnings:
        print(f"Upozorenja (označeni problemi glasnika): {len(warnings)}")
    print(f"Provereno propisa: {len(meta_files)}, grešaka: {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
