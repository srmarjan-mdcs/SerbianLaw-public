#!/usr/bin/env python3
"""Korak 1 detekcije kolizija: predlaganje kandidata.

Jednostavna, objašnjiva heuristika (osnova na koju se kasnije dodaje
semantička pretraga / LLM):
  * za svaku temu (skup ključnih reči) pronalaze se stavovi koji je uređuju;
  * iz stavova se izvlače brojčane vrednosti, uključujući opsege
    (npr. „manje od 45 ni više od 60 dana“ → [45, 60]);
  * porede se i **vertikalni** parovi (viši akt ↔ niži akt, *lex superior*)
    i **horizontalni** parovi (akti istog nivoa, npr. *lex specialis* ili
    nejednako uređenje istog pitanja u dva zakona).

Izlaz: `kolizije/kandidati.json`. Kandidat NIJE kolizija – potvrđuje se u
Lean-u (`lean/SerbianLaw/Kolizije/Pilot.lean`) ili pravnom ocenom.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
from ingest import delovi_stava  # noqa: E402
from kandidati_korpus import norm_hash, oznaka_kandidata, razlika_reci  # noqa: E402

BROJEVI = {
    "jedan": 1, "jedne": 1, "jednu": 1,
    "dva": 2, "dve": 2,
    "tri": 3, "četiri": 4, "pet": 5, "šest": 6, "sedam": 7,
    "osam": 8, "devet": 9, "deset": 10, "petnaest": 15, "dvadeset": 20, "trideset": 30,
}

_NUM = r"(?:\b\d+\b|\b(?:" + "|".join(BROJEVI) + r")\b)"
_RANGE_CONN = r"(?:\s*(?:,|ni|i|ili|do|a)\s*(?:manje od|više od|najmanje|najviše|ne više od|ne manje od)?\s*)"


def _opseg_re(jedinica: str) -> str:
    return rf"({_NUM}(?:{_RANGE_CONN}{_NUM})*)\s+{jedinica}"


TEME = {
    "rok-raspisivanja-i-okoncanja-izbora": {
        "sve": [r"raspis"],
        "bar_jedno": [r"okonča", r"dana glasanja", r"do dana glasanja"],
        "vrednost": _opseg_re(r"dana\b"),
    },
    "izborno-pravo-uslovi": {
        "sve": [r"pravo da bira"],
        "bar_jedno": [r"biran"],
        "vrednost": None,
        # Ustav čl. 52 je opšta garancija za sve izbore, bez subjekta
        "trazi_subjekt": False,
    },
    "trajanje-mandata": {
        "sve": [r"(?:bira|biraju) (?:se )?na|mandat .*traje"],
        "bar_jedno": [r"godin"],
        "vrednost": _opseg_re(r"godin\w*"),
    },
    "broj-poslanika": {
        "sve": [r"narodnih poslanika"],
        "bar_jedno": [r"\b250\b|čini \d+"],
        "vrednost": r"\b(\d{3})\b",
    },
}


def vrednosti(tekst: str, uzorak: str | None) -> list[int]:
    if not uzorak:
        return []
    out: list[int] = []
    for m in re.finditer(uzorak, tekst):
        for tok in re.findall(_NUM, m.group(1)):
            out.append(int(tok) if tok.isdigit() else BROJEVI[tok])
    return sorted(set(out))


def main() -> None:
    akti = []
    for meta_path in sorted((ROOT / "propisi").glob("**/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        cl = json.loads((meta_path.parent / "clanovi.json").read_text(encoding="utf-8"))
        akti.append((meta, cl))

    rang = {"ustav": 100, "zakon": 80, "uredba": 70, "pravilnik": 60}

    # Subjekti: razlikujemo izborni subjekt od organa koji samo raspisuje izbore
    # ili glasa (npr. „predsednik Republike raspisuje izbore za narodne poslanike“
    # odnosi se na narodne poslanike, ne na izbore za predsednika Republike).
    subjekti = {
        "narodni poslanici": (
            r"izbor\w* za narodne poslanike"
            r"|mandat\w* narodn\w* poslanik\w*"
            r"|narodn\w* poslanik\w*[^.;]{0,30}(?:bira|biraju|mandat)"
            r"|bira\w* za narodnog poslanika"
        ),
        "predsednik Republike": (
            r"izbor\w* za predsednika republike"
            r"|mandat\w* predsednika republike"
            r"|predsednik\w* republike[^.;]{0,30}(?:bira|biraju)"
            r"|bira\w* za predsednika republike"
        ),
        "odbornici": r"odbornik|lokaln\w* izbor",
    }

    # Zakon koji uređuje jedne izbore implicitno govori o tom subjektu.
    subjekt_akta = {"zinp": "narodni poslanici", "zipr": "predsednik Republike", "zli": "odbornici"}

    def subj(tekst: str, akt: str) -> set[str]:
        if akt in subjekt_akta:
            return {subjekt_akta[akt]}
        return {k for k, p in subjekti.items() if re.search(p, tekst)}

    pogoci: dict[str, list[dict]] = {t: [] for t in TEME}
    for meta, cl in akti:
        for c in cl["clanovi"]:
            if "samostalni_clan" in c:
                continue
            for st in c["stavovi"]:
                tekst = " ".join(delovi_stava(st))
                low = tekst.lower()
                for tema, d in TEME.items():
                    if all(re.search(p, low) for p in d["sve"]) and any(re.search(p, low) for p in d["bar_jedno"]):
                        pogoci[tema].append({
                            "id": st["id"],
                            "akt": meta["id"],
                            "vrsta": meta["vrsta"],
                            "verzija": meta["verzija"]["zakljucno_sa"],
                            "vrednosti": vrednosti(low, d["vrednost"]),
                            "subjekti": subj(low, meta["id"]),
                            "tekst": tekst,
                        })

    kandidati = []
    for tema, lst in pogoci.items():
        d = TEME[tema]
        for a in lst:
            for b in lst:
                if a["akt"] == b["akt"]:
                    continue
                ra, rb = rang.get(a["vrsta"], 0), rang.get(b["vrsta"], 0)
                if ra > rb:
                    odnos = "vertikalni"
                elif ra == rb and a["id"] < b["id"]:
                    odnos = "horizontalni"
                else:
                    continue

                if d["vrednost"]:
                    # Oba stava moraju imati izvučene vrednosti da bi poređenje imalo smisla.
                    if not a["vrednosti"] or not b["vrednosti"] or a["vrednosti"] == b["vrednosti"]:
                        continue
                else:
                    # Za uslovne odredbe bez brojeva preskačemo identičan tekst.
                    if a["tekst"] == b["tekst"]:
                        continue

                zajednicki = a["subjekti"] & b["subjekti"]
                if d.get("trazi_subjekt", True) and not zajednicki:
                    continue

                if d["vrednost"]:
                    opis = (f"Različite vrednosti: {', '.join(map(str, a['vrednosti']))} ({a['id']}) ↔ "
                            f"{', '.join(map(str, b['vrednosti']))} ({b['id']})")
                else:
                    samo_a, samo_b = razlika_reci(a["tekst"], b["tekst"])
                    opis = "Različito formulisani uslovi."
                    if samo_a:
                        opis += f" Samo u {a['id']}: „{samo_a}“."
                    if samo_b:
                        opis += f" Samo u {b['id']}: „{samo_b}“."
                if zajednicki:
                    opis += f" Subjekt: {', '.join(sorted(zajednicki))}."
                kandidati.append({
                    "id": oznaka_kandidata(a["id"], b["id"]),
                    "tema": tema,
                    "opis": opis,
                    "odnos": odnos,
                    "visa": {**{k: a[k] for k in ("id", "verzija", "vrednosti", "tekst")}, "tekst_hash": norm_hash(a["tekst"])},
                    "niza": {**{k: b[k] for k in ("id", "verzija", "vrednosti", "tekst")}, "tekst_hash": norm_hash(b["tekst"])},
                    "subjekti": sorted(zajednicki),
                    "razlog": "različite vrednosti" if d["vrednost"] else "različito formulisani uslovi",
                })

    out = ROOT / "kolizije" / "kandidati.json"
    out.write_text(
        json.dumps({"generisano_alatom": "alati/kandidati_kolizija.py", "kandidati": kandidati},
                   ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    print(f"{len(kandidati)} kandidata → {out.relative_to(ROOT)}")
    for k in kandidati:
        print(f"  {k['id']} [{k['odnos']:12} | {k['tema']}] {k['opis']}")


if __name__ == "__main__":
    main()
