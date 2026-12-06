#!/usr/bin/env python3
"""Stručne ocene nalaza: iz issue formulara u fajl i provera postojećih.

  python3 alati/strucne_ocene.py iz-issue $GITHUB_EVENT_PATH   # upiše kolizije/ocene/<nalaz>/<datum>-<autor>.json
  python3 alati/strucne_ocene.py proveri                       # CI: format, nalaz i odredbe postoje

Formular: .github/ISSUE_TEMPLATE/strucna-ocena.yml. Uputstvo: docs/strucne-ocene.md.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OCENE = ROOT / "kolizije" / "ocene"

OCENE_VREDNOSTI = {
    "saglasno": "saglasno",
    "dopuštena razlika": "razlikaDopustena",
    "kolizija": "kolizija",
    "pravna praznina": "pravnaPraznina",
    "ne može se oceniti": "neMozeSeOceniti",
}
POLJA = {  # naslov polja u telu issue-a → ključ
    "Nalaz": "nalaz", "Vaša ocena": "ocena", "Obrazloženje": "obrazlozenje",
    "Odredbe na koje se pozivate": "odredbe", "Ime i prezime": "ime", "Zvanje i uloga": "zvanje",
    "Stručni kredencijal": "kredencijal", "Javni link za proveru (nije obavezno)": "provera",
    "Sukob interesa": "sukob_interesa", "Izjave": "izjave",
}
OBAVEZNA = ["nalaz", "ocena", "obrazlozenje", "odredbe", "autor", "sukob_interesa", "datum", "izvor", "licenca"]


class Greska(Exception):
    pass


def postojeci_nalazi() -> set[str]:
    ids = {n["id"] for n in json.loads((ROOT / "kolizije" / "nalazi-lean.json").read_text(encoding="utf-8"))["nalazi"]}
    kandidati = json.loads((ROOT / "kolizije" / "kandidati.json").read_text(encoding="utf-8"))["kandidati"]
    # H-oznake dodeljuje mcp/skripte/izgradi_indeks.py redom kandidata
    ids |= {f"H-{i:04d}" for i in range(1, len(kandidati) + 1)}
    return ids


def postojece_odredbe() -> set[str]:
    ids: set[str] = set()
    for p in (ROOT / "propisi").glob("**/clanovi.json"):
        for c in json.loads(p.read_text(encoding="utf-8"))["clanovi"]:
            ids.add(c["id"])
            for s in c["stavovi"]:
                ids.add(s["id"])
                ids.update(t["id"] for t in s.get("tacke", []) if isinstance(t, dict) and t.get("id"))
    return ids


def polja_iz_tela(telo: str) -> dict[str, str]:
    """Telo issue formulara: „### Naslov“ pa vrednost do sledećeg naslova."""
    out: dict[str, str] = {}
    for blok in re.split(r"^### ", telo.replace("\r\n", "\n"), flags=re.M)[1:]:
        naslov, _, vrednost = blok.partition("\n")
        kljuc = POLJA.get(naslov.strip())
        if kljuc:
            v = vrednost.strip()
            out[kljuc] = "" if v == "_No response_" else v
    return out


def slug(tekst: str) -> str:
    t = unicodedata.normalize("NFKD", tekst.replace("đ", "dj").replace("Đ", "Dj")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:40] or "autor"


def ocena_iz_issue(issue: dict) -> dict:
    p = polja_iz_tela(issue.get("body") or "")
    nalaz = p.get("nalaz", "").strip().upper()
    if nalaz not in postojeci_nalazi():
        raise Greska(f"Nalaz „{nalaz}“ ne postoji.")
    ocena = next((v for k, v in OCENE_VREDNOSTI.items() if p.get("ocena", "").startswith(k)), None)
    if not ocena:
        raise Greska(f"Nepoznata ocena „{p.get('ocena')}“.")
    if (p.get("izjave") or "").count("- [X]") + (p.get("izjave") or "").count("- [x]") < 3:
        raise Greska("Nisu potvrđene sve izjave.")
    korpus = postojece_odredbe()
    odredbe, spoljne = [], []
    for red in (p.get("odredbe") or "").splitlines():
        red = red.strip(" -*\t")
        if not red:
            continue
        (odredbe if red in korpus else spoljne).append(red)
    for kljuc in ("obrazlozenje", "ime", "zvanje", "kredencijal", "sukob_interesa"):
        if not p.get(kljuc):
            raise Greska(f"Polje „{kljuc}“ je prazno.")
    provera = p.get("provera") or None
    if provera and not provera.startswith("https://"):
        raise Greska("Link za proveru mora počinjati sa https://.")
    return {
        "nalaz": nalaz,
        "ocena": ocena,
        "obrazlozenje": p["obrazlozenje"],
        "odredbe": odredbe,
        "spoljne_odredbe": spoljne,
        "autor": {"ime": p["ime"], "zvanje": p["zvanje"], "kredencijal": p["kredencijal"], "provera_url": provera},
        "sukob_interesa": p["sukob_interesa"],
        "datum": (issue.get("created_at") or "")[:10],
        "izvor": issue.get("html_url"),
        "licenca": "CC-BY-4.0",
    }


def proveri() -> list[str]:
    greske = []
    nalazi, korpus = postojeci_nalazi(), postojece_odredbe()
    for f in sorted(OCENE.glob("*/*.json")):
        try:
            o = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as ex:
            greske.append(f"{f}: neispravan JSON ({ex})")
            continue
        rel = f.relative_to(ROOT)
        for k in OBAVEZNA:
            if not o.get(k):
                greske.append(f"{rel}: nedostaje „{k}“")
        if o.get("nalaz") != f.parent.name:
            greske.append(f"{rel}: nalaz {o.get('nalaz')} ne odgovara folderu {f.parent.name}")
        if o.get("nalaz") not in nalazi:
            greske.append(f"{rel}: nalaz {o.get('nalaz')} ne postoji")
        if o.get("ocena") not in OCENE_VREDNOSTI.values():
            greske.append(f"{rel}: nepoznata ocena {o.get('ocena')}")
        for i in o.get("odredbe", []):
            if i not in korpus:
                greske.append(f"{rel}: odredba {i} nije u korpusu")
        for k in ("ime", "zvanje", "kredencijal"):
            if not (o.get("autor") or {}).get(k):
                greske.append(f"{rel}: autor bez „{k}“")
    return greske


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "proveri":
        greske = proveri()
        print("\n".join(greske) or f"Stručne ocene: {len(list(OCENE.glob('*/*.json')))} fajlova, bez grešaka.")
        return 1 if greske else 0
    if len(sys.argv) == 3 and sys.argv[1] == "iz-issue":
        issue = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))["issue"]
        try:
            o = ocena_iz_issue(issue)
        except Greska as ex:
            print(f"GREŠKA: {ex}")
            return 2
        put = OCENE / o["nalaz"] / f"{o['datum']}-{slug(o['autor']['ime'])}-{issue['number']}.json"
        put.parent.mkdir(parents=True, exist_ok=True)
        put.write_text(json.dumps(o, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(put.relative_to(ROOT).as_posix())
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
