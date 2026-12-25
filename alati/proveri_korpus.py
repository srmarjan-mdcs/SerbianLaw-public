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
     sa tog spiska nije istovremeno i u `propisi/`;
  7. Podzakonski akti (`propisi/podzakonski/`): spisak `registar/podzakonski-uvoz.json` i
     direktorijumi se slažu; `polozaj` je konstruktor `Polozaj` iz Lean-a (ili null); svaki akt iz
     `osnov_donosenja` postoji u korpusu i hijerarhijski je viši (*lex superior*, `Polozaj.visiOd`);
     članovi osnova koji ne postoje u važećem tekstu zakona su upozorenje (moguće zastarelo pozivanje);
  8. `istorija.json` (raniji tekst izmenjenih članova): verzije se nastavljaju jedna na drugu, a
     poslednja je ona iz `clanovi.json`.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))  # radi i kao `import alati.proveri_korpus` iz korena repoa
import istorija  # noqa: E402
from uvoz_podzakonskih import POLOZAJI, polozaj_zakona, visi_od  # noqa: E402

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


def proveri_podzakonske(koren: Path, akti: dict[str, tuple[Path, dict]]) -> tuple[list[str], list[str]]:
    """(greške, upozorenja) za podzakonske akte; `akti`: id → (direktorijum, meta) za ceo korpus."""
    greske, upozorenja = [], []
    uvoz_f = koren / "registar" / "podzakonski-uvoz.json"
    uvoz = json.loads(uvoz_f.read_text(encoding="utf-8")) if uvoz_f.exists() else {}
    podz = {i: (d, m) for i, (d, m) in akti.items() if "podzakonski" in d.relative_to(koren / "propisi").parts[:1]}
    for i, v in uvoz.items():
        if v["ishod"] == "uvezen" and i not in podz:
            greske.append(f"podzakonski: {i} je u registar/podzakonski-uvoz.json kao uvezen, a nema ga u propisi/")
        if v["ishod"] == "izostavljen" and i in podz:
            greske.append(f"podzakonski: {i} je izostavljen u registar/podzakonski-uvoz.json, a postoji u propisi/")
    clanovi_cache: dict[str, set[str]] = {}
    for i, (d, m) in sorted(podz.items()):
        rel = d.relative_to(koren).as_posix()
        if uvoz.get(i, {}).get("ishod") != "uvezen":
            greske.append(f"{rel}: nema ga u registar/podzakonski-uvoz.json (pokreni alati/uvoz_podzakonskih.py)")
        pol = m.get("polozaj")
        if pol is not None and pol not in POLOZAJI:
            greske.append(f"{rel}: polozaj {pol!r} nije konstruktor Polozaj (lean/SerbianLaw/Osnove/Akt.lean)")
        for o in m.get("osnov_donosenja") or []:
            if o["akt"] is None:
                continue
            if o["akt"] not in akti:
                greske.append(f"{rel}: osnov donošenja {o['akt']} nije u korpusu")
                continue
            vm = akti[o["akt"]][1]
            vp = vm.get("polozaj") or polozaj_zakona(vm["vrsta"])
            # nepoznat položaj (Poslovnik Vlade, strategija) je neuporediv, pa nije ni greška
            if pol is not None and vp is not None and not visi_od(vp, pol):
                greske.append(f"{rel}: osnov donošenja {o['akt']} ({vp}) nije viši od akta ({pol}) – lex superior")
            if o["akt"] not in clanovi_cache:
                cl = json.loads((akti[o["akt"]][0] / "clanovi.json").read_text(encoding="utf-8"))
                clanovi_cache[o["akt"]] = {c["broj"] for c in cl["clanovi"] if "samostalni_clan" not in c}
            nema = [c for c in o["clanovi"] if c not in clanovi_cache[o["akt"]]]
            if nema:
                upozorenja.append(f"{rel}: osnov {o['akt']} čl. {', '.join(nema)} ne postoji u važećem tekstu")
    return greske, upozorenja


def main() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    meta_files = sorted((ROOT / "propisi").glob("**/meta.json"))
    if not meta_files:
        print("GREŠKA: nije pronađen nijedan propis u propisi/")
        return 1

    u_korpusu: set[str] = set()
    akti: dict[str, tuple[Path, dict]] = {}
    for meta_path in meta_files:
        d = meta_path.parent
        rel = str(d.relative_to(ROOT))
        meta_raw = meta_path.read_text(encoding="utf-8")
        meta = json.loads(meta_raw)
        u_korpusu |= {meta["id"], d.name, (meta.get("izvor") or {}).get("pis_guid")} - {None}
        akti[meta["id"]] = (d, meta)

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

        if ist := istorija.ucitaj(d):
            errors += [f"{rel}/istorija.json: {x}" for x in istorija.proveri(ist, cl)]

        md_text = (d / "tekst.md").read_text(encoding="utf-8")
        anchors = ANCHOR_RE.findall(md_text)
        dup_anchors = [k for k, v in Counter(anchors).items() if v > 1]
        if dup_anchors:
            errors.append(f"{rel}/tekst.md: duplirana HTML sidra ({len(dup_anchors)}): {dup_anchors[:5]}")

    errors += proveri_pokrivenost(ROOT, u_korpusu)
    g, u = proveri_podzakonske(ROOT, akti)
    errors += g
    for x in u:
        print("UPOZORENJE", x)

    for e in errors:
        print("GREŠKA", e)
    if warnings:
        print(f"Upozorenja (označeni problemi glasnika): {len(warnings)}")
    print(f"Provereno propisa: {len(meta_files)}, grešaka: {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
