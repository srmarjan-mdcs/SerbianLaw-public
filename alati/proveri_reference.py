#!/usr/bin/env python3
"""Proverava da li reference u Lean formalizacijama odgovaraju korpusu.

Podržava dva režima:
  1. Iz kompajliranog Lean okruženja (preporučeno, bez regex-a):
       python3 alati/proveri_reference.py --from-json -
     (ulaz je izlaz komande `lake exe izvezi-reference`), ili:
       python3 alati/proveri_reference.py --lean
  2. Statički pregled `.lean` fajlova (podrazumevano kad Lean nije instaliran):
     prepoznaje `ref`, `refT`, `refIzm` i direktne strukture `{ akt := ... }`.

Za svaku referencu proverava:
  * akt postoji u `propisi/**/meta.json`,
  * član (uključujući samostalne članove izmena), stav i tačka postoje,
  * `tekstHash` (ako je naveden) odgovara normalizovanom tekstu citirane odredbe,
  * verzija akta je aktuelna (`verzija.zakljucno_sa`); ako je akt dobio novi
    glasnik ali se tekst stava nije promenio (`tekstHash` se poklapa), to se
    jasno razdvaja od stvarne izmene teksta.

Kada ulaz sadrži i listu `akti` iz `Akti.lean`, proverava njihovu usklađenost
sa `propisi/**/meta.json`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
from ingest import broj_stava, delovi_stava  # noqa: E402

_HASH_OPT = r'(?:\s+\(some\s+"([0-9a-f]+)"\))?'
REF_RE = re.compile(r'\bref\s+"([^"]+)"\s+"([^"]+)"\s+(\d+)\s+"([^"]+)"' + _HASH_OPT)
REFT_RE = re.compile(r'\brefT\s+"([^"]+)"\s+"([^"]+)"\s+(\d+)\s+(\d+)\s+"([^"]+)"' + _HASH_OPT)
REFIZM_RE = re.compile(r'\brefIzm\s+"([^"]+)"\s+"([^"]+)"\s+"([^"]+)"\s+(\d+)\s+"([^"]+)"' + _HASH_OPT)
STRUCT_RE = re.compile(r'\{[^{}]*\bakt\s*:=\s*"([^"]+)"[^{}]*\}', re.S)


def norm_hash(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode("utf-8")).hexdigest()[:12]


def nadji_stav(clan: dict, stav: int) -> dict | None:
    """Stav po broju iz akta (`broj` se razlikuje od rednog kad su raniji stavovi brisani)."""
    return next((s for i, s in enumerate(clan["stavovi"], 1) if broj_stava(s, i) == str(stav)), None)


def provision_text(clan: dict, stav: int, tacka: int) -> str:
    if stav == 0:
        parts = []
        for st in clan["stavovi"]:
            parts.extend(delovi_stava(st))
        return "\n".join(parts)
    st = nadji_stav(clan, stav)
    if tacka > 0:
        return st["tacke"][tacka - 1]["tekst"]
    return "\n".join(delovi_stava(st))


def load_corpus() -> dict[str, dict]:
    corpus = {}
    for meta_path in sorted((ROOT / "propisi").glob("**/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        clanovi = json.loads((meta_path.parent / "clanovi.json").read_text(encoding="utf-8"))
        osnovni = {}
        samostalni = {}
        for c in clanovi["clanovi"]:
            if "samostalni_clan" in c:
                gls = c["samostalni_clan"].get("sluzbeni_glasnik") or []
                for g in gls:
                    samostalni.setdefault((g, c["broj"]), c)  # ponovljen broj: referenca je na prvi
            else:
                # tačka i odeljak akta bez članova imaju prefiks u oznaci („tac-3“), da se ne pomešaju sa članom 3
                osnovni.setdefault(c["id"].split("/", 1)[1] if "jedinica" in c else c["broj"], c)
        corpus[meta["id"]] = {"meta": meta, "clanovi": osnovni, "samostalni": samostalni}
    return corpus


def _strip_comments(text: str) -> str:
    # Uklanja blok-komentare /- ... -/ i linijske komentare -- ...
    text = re.sub(r"/-.*?-/", lambda m: "\n" * m.group(0).count("\n"), text, flags=re.S)
    return "\n".join(line.split("--", 1)[0] for line in text.splitlines())


def _strip_examples(text: str) -> str:
    """Zamenjuje `example ...` blokove praznim linijama (čuva brojeve linija),
    da ilustrativni primeri ne ulaze u statičku proveru referenci."""
    out: list[str] = []
    in_example_indent: int | None = None
    for line in text.splitlines():
        stripped = line.lstrip()
        indent = len(line) - len(stripped)
        if in_example_indent is not None:
            if not stripped or indent > in_example_indent:
                out.append("")
                continue
            in_example_indent = None
        if re.match(r"example\b", stripped):
            in_example_indent = indent
            out.append("")
            continue
        out.append(line)
    return "\n".join(out)


def extract_static_refs() -> list[dict]:
    refs: list[dict] = []
    for lean_file in sorted((ROOT / "lean").glob("**/*.lean")):
        if ".lake" in lean_file.parts:
            continue
        rel = lean_file.relative_to(ROOT).as_posix()
        cleaned = _strip_examples(_strip_comments(lean_file.read_text(encoding="utf-8")))
        for lineno, line in enumerate(cleaned.splitlines(), 1):
            where = f"{rel}:{lineno}"
            for akt, clan, stav, verzija, th in REF_RE.findall(line):
                refs.append({
                    "ime": where, "akt": akt, "clan": clan, "stav": int(stav),
                    "tacka": 0, "verzija": verzija, "samostalniGlasnik": None,
                    "tekstHash": th or None,
                })
            for akt, clan, stav, tacka, verzija, th in REFT_RE.findall(line):
                refs.append({
                    "ime": where, "akt": akt, "clan": clan, "stav": int(stav),
                    "tacka": int(tacka), "verzija": verzija, "samostalniGlasnik": None,
                    "tekstHash": th or None,
                })
            for akt, gl, clan, stav, verzija, th in REFIZM_RE.findall(line):
                refs.append({
                    "ime": where, "akt": akt, "clan": clan, "stav": int(stav),
                    "tacka": 0, "verzija": verzija, "samostalniGlasnik": gl,
                    "tekstHash": th or None,
                })
        # Direktne strukture `{ akt := "...", clan := "...", ... }`
        for m in STRUCT_RE.finditer(cleaned):
            blk = m.group(0)
            m_clan = re.search(r'\bclan\s*:=\s*"([^"]+)"', blk)
            m_ver = re.search(r'\bverzija\s*:=\s*"([^"]+)"', blk)
            if not (m_clan and m_ver):
                continue
            m_stav = re.search(r'\bstav\s*:=\s*(\d+)', blk)
            m_tacka = re.search(r'\btacka\s*:=\s*(\d+)', blk)
            m_sam = re.search(r'\bsamostalniGlasnik\s*:=\s*some\s+"([^"]+)"', blk)
            m_hash = re.search(r'\btekstHash\s*:=\s*some\s+"([0-9a-f]+)"', blk)
            lineno = cleaned[: m.start()].count("\n") + 1
            refs.append({
                "ime": f"{rel}:{lineno}",
                "akt": m.group(1),
                "clan": m_clan.group(1),
                "stav": int(m_stav.group(1)) if m_stav else 0,
                "tacka": int(m_tacka.group(1)) if m_tacka else 0,
                "verzija": m_ver.group(1),
                "samostalniGlasnik": m_sam.group(1) if m_sam else None,
                "tekstHash": m_hash.group(1) if m_hash else None,
            })
    return refs


def validate(refs: list[dict], lean_akti: list[dict] | None, allow_unchanged_text: bool) -> int:
    corpus = load_corpus()
    errors: list[str] = []
    stale_changed: list[str] = []
    stale_unchanged: list[str] = []
    ok = 0

    for r in refs:
        where = r.get("ime", "<nepoznato>")
        akt = r["akt"]
        clan = r["clan"]
        stav = int(r.get("stav", 0))
        tacka = int(r.get("tacka", 0))
        verzija = r["verzija"]
        sam = r.get("samostalniGlasnik")
        expected_hash = r.get("tekstHash")

        if akt not in corpus:
            errors.append(f"{where}: nepoznat akt '{akt}'")
            continue

        if sam:
            c = corpus[akt]["samostalni"].get((sam, clan))
            label = f"{akt}/izm-{sam.replace('/', '-')}/cl-{clan}"
        else:
            c = corpus[akt]["clanovi"].get(clan)
            label = f"{akt} čl. {clan}"

        if c is None:
            errors.append(f"{where}: ne postoji {label}")
            continue
        if stav and nadji_stav(c, stav) is None:
            errors.append(f"{where}: {label} nema stav {stav}")
            continue
        if tacka:
            if stav == 0:
                errors.append(f"{where}: {label} navodi tačku {tacka} bez stava")
                continue
            if tacka > len(nadji_stav(c, stav)["tacke"]):
                errors.append(f"{where}: {label} st. {stav} nema tačku {tacka}")
                continue

        actual_hash = norm_hash(provision_text(c, stav, tacka))
        hash_matches = expected_hash is not None and expected_hash == actual_hash
        if expected_hash is not None and expected_hash != actual_hash:
            errors.append(
                f"{where}: {label} st. {stav} ima izmenjen tekst "
                f"(očekivan hash {expected_hash}, stvarni {actual_hash})"
            )
            continue

        current = corpus[akt]["meta"]["verzija"]["zakljucno_sa"]
        if verzija != current:
            if hash_matches:
                stale_unchanged.append(
                    f"{where}: {label} vezan za verziju {verzija}, važeća je {current} "
                    f"(tekst stava nepromenjen, hash {actual_hash})"
                )
            else:
                stale_changed.append(
                    f"{where}: {label} formalizovan po verziji {verzija}, a važeća je {current}"
                )
            continue
        ok += 1

    # Provera usklađenosti Akti.lean sa propisi/**/meta.json (kad dolazi iz Lean izvoza).
    # Lean je selektivan: Akti.lean sadrži samo akte koji se formalizuju, pa akt iz korpusa
    # koji nije u Akti.lean nije greška; svaki akt iz Akti.lean mora biti u korpusu i usklađen.
    if lean_akti is not None:
        lean_by_id = {a["id"]: a for a in lean_akti}
        for akt_id, info in sorted(corpus.items()):
            meta = info["meta"]
            if akt_id not in lean_by_id:
                continue
            la = lean_by_id[akt_id]
            meta_gl = [g["broj"] for g in meta["sluzbeni_glasnik"]]
            if la["glasnici"] != meta_gl:
                errors.append(
                    f"Akti.lean ({akt_id}): glasnici {la['glasnici']} != meta.json {meta_gl}"
                )
            meta_dat = [g.get("datum_objave") for g in meta["sluzbeni_glasnik"]]
            lean_dat = la.get("datumiObjave")
            if lean_dat is not None and lean_dat != meta_dat:
                errors.append(
                    f"Akti.lean ({akt_id}): datumi objave {lean_dat} != meta.json {meta_dat}"
                )
            if la["verzija"] != meta["verzija"]["zakljucno_sa"]:
                errors.append(
                    f"Akti.lean ({akt_id}): verzija {la['verzija']} != meta.json {meta['verzija']['zakljucno_sa']}"
                )
        for akt_id in sorted(lean_by_id):
            if akt_id not in corpus:
                errors.append(f"Akti.lean: akt '{akt_id}' ne postoji u korpusu")

    for e in errors:
        print("GREŠKA            ", e)
    for s in stale_changed:
        print("ZASTARELO         ", s)
    for s in stale_unchanged:
        print("NOVA VERZIJA AKTA ", s)

    print(
        f"Ispravnih referenci: {ok}, grešaka: {len(errors)}, "
        f"zastarelih: {len(stale_changed)}, nova verzija (tekst isti): {len(stale_unchanged)}"
    )
    if errors or stale_changed or (stale_unchanged and not allow_unchanged_text):
        return 1
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Provera Lean referenci prema korpusu propisa.")
    ap.add_argument("--from-json", help="Putanja do JSON izvoza iz `lake exe izvezi-reference` (ili '-' za stdin).")
    ap.add_argument("--lean", action="store_true", help="Pokreni `lake exe izvezi-reference` direktno.")
    ap.add_argument(
        "--dozvoli-nepromenjen-tekst",
        action="store_true",
        help="Ne vraćaj grešku ako se promenila verzija akta ali je `tekstHash` stava identičan.",
    )
    ap.add_argument(
        "--zapisi-nalaze",
        action="store_true",
        help="Uz --lean/--from-json: upiši registar nalaza u kolizije/nalazi-lean.json umesto da ga proveriš.",
    )
    args = ap.parse_args()

    lean_akti: list[dict] | None = None
    lean_nalazi: list[dict] | None = None
    if args.from_json:
        raw = sys.stdin.read() if args.from_json == "-" else Path(args.from_json).read_text(encoding="utf-8")
        # lake exe može ispisati linije build-a pre JSON-a ako nije već izgrađen
        start = raw.find("{")
        data = json.loads(raw[start:])
        refs = data["reference"]
        lean_akti = data.get("akti")
        lean_nalazi = data.get("nalazi")
    elif args.lean:
        proc = subprocess.run(
            ["lake", "exe", "izvezi-reference"],
            cwd=ROOT / "lean",
            capture_output=True,
            text=True,
            check=True,
        )
        start = proc.stdout.find("{")
        data = json.loads(proc.stdout[start:])
        refs = data["reference"]
        lean_akti = data.get("akti")
        lean_nalazi = data.get("nalazi")
    else:
        refs = extract_static_refs()

    rc = validate(refs, lean_akti, allow_unchanged_text=args.dozvoli_nepromenjen_tekst)
    if lean_nalazi is not None:
        rc = max(rc, proveri_nalaze(lean_nalazi, zapisi=args.zapisi_nalaze))
    return rc


NALAZI_JSON = ROOT / "kolizije" / "nalazi-lean.json"


def proveri_nalaze(nalazi: list[dict], zapisi: bool) -> int:
    """`kolizije/nalazi-lean.json` (ulaz za indeks MCP servera) mora odgovarati
    registru `Kolizije.nalazi` iz kompajliranog Lean okruženja."""
    if zapisi:
        sadrzaj = {
            "generisano_alatom": "lake exe izvezi-reference → alati/proveri_reference.py --lean --zapisi-nalaze",
            "nalazi": nalazi,
        }
        NALAZI_JSON.write_text(json.dumps(sadrzaj, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"Upisano nalaza: {len(nalazi)} → {NALAZI_JSON.relative_to(ROOT)}")
        return 0
    sacuvano = json.loads(NALAZI_JSON.read_text(encoding="utf-8"))["nalazi"] if NALAZI_JSON.exists() else None
    if sacuvano != nalazi:
        print(
            "GREŠKA: kolizije/nalazi-lean.json nije usklađen sa Kolizije.nalazi u Lean-u. "
            "Pokreni: python3 alati/proveri_reference.py --lean --zapisi-nalaze"
        )
        return 1
    print(f"Registar nalaza usklađen sa Lean-om: {len(nalazi)} nalaza.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
