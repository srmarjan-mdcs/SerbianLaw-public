#!/usr/bin/env python3
"""Korak 1b detekcije kolizija: ocena kandidata u lokalnoj Claude sesiji (bez API ključa).

Ocena se radi lokalno, posle ažuriranja baze, u Claude (Code) sesiji na laptopu:
skripta priprema parove koji nemaju važeću ocenu, Claude ih ocenjuje po uputstvu
`.claude/commands/oceni-kolizije.md`, a skripta proverava i upisuje rezultat.

  python3 alati/oceni_kandidate.py stanje
      koliko kandidata ima, koliko je ocenjeno i koliko čeka ocenu
  python3 alati/oceni_kandidate.py pripremi [--najvise 200]
      → kolizije/rad/za-ocenu.jsonl: jedan par po redu, sa tekstom obe odredbe
  python3 alati/oceni_kandidate.py upisi kolizije/rad/ocene.jsonl
      proverava ocene (oznaka, dozvoljene vrednosti, tekst se nije promenio)
      i upisuje ih u kolizije/ocene-llm.json
  python3 alati/oceni_kandidate.py proveri [--osnova origin/main]
      CI: pada ako neki kandidat koji je nov ili izmenjen u odnosu na osnovnu
      granu nema važeću ocenu (korak ocene je preskočen); stari zaostatak samo upozorava

Ocena važi dok se tekst nijedne od dve odredbe ne promeni (heš), pa se posle
izmene korpusa ocenjuju samo novi i izmenjeni parovi.

LLM ocena NIJE pravno mišljenje ni dokaz: na sajtu je označena kao „LLM ocena“,
a potvrda je Lean (za formalizabilne) ili stručna ocena.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
from ingest import delovi_stava  # noqa: E402
from kandidati_korpus import norm_hash, oznaka_kandidata  # noqa: E402

OCENE = ROOT / "kolizije" / "ocene-llm.json"
RAD = ROOT / "kolizije" / "rad"           # radni fajlovi, ne idu u git
UPUTSTVO = ".claude/commands/oceni-kolizije.md"

# zakon ↔ zakon / Ustav, i podzakonski akt ↔ zakon na osnovu kog je donet
FAJLOVI_KORPUSA = ("kandidati-korpus.json", "kandidati-podzakonski.json")

OCENE_VREDNOSTI = ("kolizija", "razlika-dopustena", "nije-ista-materija")
PRAVILA = ("lex superior", "lex specialis", "lex posterior", "izuzetak", "nijedno")


def korpus_tekstovi(potrebni: set[str]) -> tuple[dict[str, dict], dict[str, dict]]:
    stavovi, akti = {}, {}
    akti_potrebni = {p.split("/", 1)[0] for p in potrebni}
    for meta_path in sorted((ROOT / "propisi").glob("**/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta["id"] not in akti_potrebni:
            continue
        gl = meta.get("sluzbeni_glasnik") or []
        akti[meta["id"]] = {"naziv": meta["naziv"], "glasnici": ", ".join(g["broj"] for g in gl)}
        cl = json.loads((meta_path.parent / "clanovi.json").read_text(encoding="utf-8"))
        for c in cl["clanovi"]:
            for st in c.get("stavovi", []):
                if st["id"] in potrebni:
                    tekst = " ".join(delovi_stava(st))
                    stavovi[st["id"]] = {"tekst": tekst, "clan": c.get("broj"), "naslov": c.get("naslov") or "",
                                         "akt": meta["id"]}
    return stavovi, akti


def parovi_kandidata() -> list[dict]:
    out = []
    pilot = json.loads((ROOT / "kolizije" / "kandidati.json").read_text(encoding="utf-8"))["kandidati"]
    for k in pilot:
        out.append({"id": k["id"], "a": k["visa"] if "visa" in k else k["prva"],
                    "b": k["niza"] if "niza" in k else k["druga"], "signal": k["opis"], "odnos": k["odnos"]})
    vidjeno = {k["id"] for k in out}
    for ime in FAJLOVI_KORPUSA:
        p = ROOT / "kolizije" / ime
        if not p.exists():
            continue
        for k in json.loads(p.read_text(encoding="utf-8"))["kandidati"]:
            if k["id"] not in vidjeno:
                vidjeno.add(k["id"])
                out.append({"id": k["id"], "a": k["prva"], "b": k["druga"], "signal": k["opis"], "odnos": k["odnos"],
                            "noviji": k.get("noviji")})
    return out


def ucitaj_ocene() -> dict[str, dict]:
    if not OCENE.exists():
        return {}
    return {o["id"]: o for o in json.loads(OCENE.read_text(encoding="utf-8"))["ocene"]}


def sacuvaj(ocene: dict[str, dict]) -> None:
    import datetime as dt
    OCENE.write_text(json.dumps({"generisano_alatom": "alati/oceni_kandidate.py",
                                 "azurirano": dt.date.today().isoformat(),
                                 "ocene": [ocene[k] for k in sorted(ocene)]}, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")


def stanje_parova() -> tuple[list[dict], dict, dict, dict[str, dict]]:
    """Svi kandidati sa važećim heševima, tekstovi (i za odredbe iz postojećih ocena) i postojeće ocene."""
    parovi = parovi_kandidata()
    ocene = ucitaj_ocene()
    stavovi, akti = korpus_tekstovi({x["id"] for p in parovi for x in (p["a"], p["b"])}
                                    | {i for o in ocene.values() for i in o.get("odredbe", [])})
    parovi = [p for p in parovi if p["a"]["id"] in stavovi and p["b"]["id"] in stavovi]
    for p in parovi:
        for x in (p["a"], p["b"]):
            x["tekst_hash"] = norm_hash(stavovi[x["id"]]["tekst"])
    return parovi, stavovi, akti, ocene


def hesevi(p: dict) -> dict[str, str]:
    """Heš teksta po oznaci odredbe: ne zavisi od toga koja je strana „prva“."""
    return {p["a"]["id"]: p["a"]["tekst_hash"], p["b"]["id"]: p["b"]["tekst_hash"]}


def vazi(p: dict, ocene: dict[str, dict]) -> bool:
    return ocene.get(p["id"], {}).get("tekst_hash") == hesevi(p)


def ocena_jos_vazi(o: dict, stavovi: dict) -> bool:
    """Ocena para koji više nije kandidat ostaje kao keš dok obe odredbe postoje sa istim tekstom
    (TF-IDF je globalan: dopuna korpusa može da izbaci i vrati neizmenjen par)."""
    h = o.get("tekst_hash")
    return isinstance(h, dict) and all(i in stavovi and norm_hash(stavovi[i]["tekst"]) == v for i, v in h.items())


def odredba(x: dict, stavovi: dict, akti: dict) -> dict:
    s = stavovi[x["id"]]
    a = akti[s["akt"]]
    return {"id": x["id"], "akt": a["naziv"], "glasnik": a["glasnici"], "clan": s["clan"],
            "stav": x["id"].rsplit("/st-", 1)[-1], "naslov_clana": s["naslov"], "tekst": s["tekst"]}


def cmd_stanje(_a) -> int:
    parovi, _s, _ak, ocene = stanje_parova()
    vazece = [p for p in parovi if vazi(p, ocene)]
    print(f"{len(parovi)} kandidata, {len(vazece)} sa važećom ocenom, {len(parovi) - len(vazece)} čeka ocenu")
    print("ocene:", dict(Counter(ocene[p["id"]]["ocena"] for p in vazece)))
    return 0


def cmd_pripremi(a) -> int:
    parovi, stavovi, akti, ocene = stanje_parova()
    nove = [p for p in parovi if not vazi(p, ocene)][:a.najvise]
    RAD.mkdir(parents=True, exist_ok=True)
    izlaz = a.izlaz or RAD / "za-ocenu.jsonl"
    with open(izlaz, "w", encoding="utf-8") as f:
        for p in nove:
            f.write(json.dumps({"id": p["id"], "odnos": p["odnos"], "signal": p["signal"],
                                **({"noviji": p["noviji"]} if p.get("noviji") else {}),
                                "napomena": "Brojevi Sl. glasnika su za ceo akt; datum izmene pojedinačnog stava nije "
                                            "poznat, pa lex posterior po aktu ne mora da važi za odredbu.",
                                "a": odredba(p["a"], stavovi, akti), "b": odredba(p["b"], stavovi, akti)},
                               ensure_ascii=False) + "\n")
    print(f"{len(nove)} parova → {izlaz.relative_to(ROOT) if izlaz.is_relative_to(ROOT) else izlaz}")
    print(f"Oceni ih po uputstvu {UPUTSTVO} i upiši: python3 alati/oceni_kandidate.py upisi kolizije/rad/ocene.jsonl")
    return 0


MAKS_PONAVLJANJA = 3  # isto (normalizovano) obrazloženje sme da se javi najviše toliko puta u celoj bazi


def normalizuj_obrazlozenje(t: str) -> str:
    """Obrazloženje bez navoda, zagrada i brojeva: otkriva šablonske tekstove kojima su menjani samo nazivi i rokovi."""
    import re
    t = re.sub(r"„[^“”]*[“”]|\"[^\"]*\"|\([^)]*\)", "", t)
    t = re.sub(r"\d+", "#", t.lower())
    return re.sub(r"\s+", " ", t).strip()


def cmd_upisi(a) -> int:
    parovi, stavovi, _ak, ocene = stanje_parova()
    po_id = {p["id"]: p for p in parovi}
    greske, nove = [], {}
    for br, red in enumerate(a.fajl.read_text(encoding="utf-8").splitlines(), 1):
        if not red.strip():
            continue
        try:
            o = json.loads(red)
        except json.JSONDecodeError as ex:
            greske.append(f"red {br}: neispravan JSON ({ex})")
            continue
        p = po_id.get(o.get("id"))
        if not p:
            greske.append(f"red {br}: nepoznat kandidat {o.get('id')}")
            continue
        if o.get("ocena") not in OCENE_VREDNOSTI:
            greske.append(f"red {br} ({p['id']}): ocena mora biti jedno od {OCENE_VREDNOSTI}")
            continue
        if o.get("pravilo") not in PRAVILA:
            greske.append(f"red {br} ({p['id']}): pravilo mora biti jedno od {PRAVILA}")
            continue
        if not str(o.get("obrazlozenje", "")).strip() or not isinstance(o.get("formalizabilno"), bool):
            greske.append(f"red {br} ({p['id']}): nedostaje obrazlozenje ili formalizabilno (true/false)")
            continue
        nove[p["id"]] = {"id": p["id"], "ocena": o["ocena"], "pravilo": o["pravilo"],
                         "obrazlozenje": o["obrazlozenje"].strip(), "formalizabilno": o["formalizabilno"],
                         "model": o.get("model") or "claude (lokalna sesija)",
                         "odredbe": [p["a"]["id"], p["b"]["id"]],
                         "tekst_hash": hesevi(p)}
    # šablon umesto pojedinačne ocene: isto obrazloženje za mnogo različitih parova se odbija
    broj = Counter(normalizuj_obrazlozenje(o["obrazlozenje"]) for i, o in ocene.items() if i not in nove)
    broj.update(normalizuj_obrazlozenje(o["obrazlozenje"]) for o in nove.values())
    for i in [i for i, o in nove.items() if broj[normalizuj_obrazlozenje(o["obrazlozenje"])] > MAKS_PONAVLJANJA]:
        greske.append(f"{i}: isto obrazloženje se javlja {broj[normalizuj_obrazlozenje(nove[i]['obrazlozenje'])]} puta "
                      f"(dozvoljeno {MAKS_PONAVLJANJA}); svaki par treba oceniti pojedinačno")
        del nove[i]
    for g in greske:
        print("GREŠKA:", g, file=sys.stderr)
    ocene.update(nove)
    # briše se samo ocena čija je odredba ukinuta ili izmenjena; par koji je samo ispao iz kandidata ostaje kao keš
    ocene = {i: o for i, o in ocene.items() if ocena_jos_vazi(o, stavovi)}
    sacuvaj(ocene)
    print(f"upisano {len(nove)} ocena: {dict(Counter(o['ocena'] for o in nove.values()))}; grešaka: {len(greske)}")
    return 1 if greske else 0


def kandidati_na_grani(osnova: str) -> dict[str, list] | None:
    """{id: {odredba: heš}} iz kandidata na osnovnoj grani; None ako tamo nema fajla."""
    import subprocess
    out = {}
    nadjen = False
    for ime in ("kandidati.json", *FAJLOVI_KORPUSA):
        r = subprocess.run(["git", "show", f"{osnova}:kolizije/{ime}"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            continue
        for k in json.loads(r.stdout)["kandidati"]:
            a, b = (k.get("visa") or k.get("prva")), (k.get("niza") or k.get("druga"))
            out[k.get("id") or oznaka_kandidata(a["id"], b["id"])] = {a["id"]: a.get("tekst_hash"),
                                                                       b["id"]: b.get("tekst_hash")}
            nadjen = nadjen or ime == "kandidati-korpus.json"
    return out if nadjen else None


KOMANDA = ("python3 alati/kandidati_korpus.py && python3 alati/kandidati_podzakonski.py && python3 alati/oceni_kandidate.py pripremi, "
           f"pa u Claude sesiji /oceni-kolizije ({UPUTSTVO}), pa python3 alati/oceni_kandidate.py upisi kolizije/rad/ocene.jsonl")


def cmd_proveri(a) -> int:
    parovi, _s, _ak, ocene = stanje_parova()
    bez = [p for p in parovi if not vazi(p, ocene)]
    stari = kandidati_na_grani(a.osnova) if a.osnova else None
    if stari is None:
        obavezni, zaostatak = [], bez
    else:
        obavezni = [p for p in bez if stari.get(p["id"]) != hesevi(p)]
        zaostatak = [p for p in bez if p not in obavezni]
    if zaostatak:
        print(f"::warning title=Kolizije bez LLM ocene::{len(zaostatak)} ranijih kandidata još nema ocenu. "
              f"Lokalno: {KOMANDA}")
    if obavezni:
        print(f"::error title=Preskočena LLM ocena kolizija::{len(obavezni)} novih ili izmenjenih kandidata nema "
              f"ocenu (npr. {', '.join(p['id'] for p in obavezni[:5])}). Lokalno: {KOMANDA}")
        return 1
    print(f"Ocene kolizija: {len(parovi) - len(bez)} od {len(parovi)} kandidata ima važeću ocenu.")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="komanda", required=True)
    sub.add_parser("stanje").set_defaults(f=cmd_stanje)
    p = sub.add_parser("pripremi")
    p.add_argument("--najvise", type=int, default=200, help="najviše parova u jednoj turi")
    p.add_argument("--izlaz", type=Path)
    p.set_defaults(f=cmd_pripremi)
    p = sub.add_parser("upisi")
    p.add_argument("fajl", type=Path)
    p.set_defaults(f=cmd_upisi)
    p = sub.add_parser("proveri")
    p.add_argument("--osnova", help="git referenca osnovne grane (npr. origin/main)")
    p.set_defaults(f=cmd_proveri)
    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
