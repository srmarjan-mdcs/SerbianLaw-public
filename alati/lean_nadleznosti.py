#!/usr/bin/env python3
"""Lean za nadležnosti: ko sme da preduzme radnju po zakonu, a ko po podzakonskom aktu (bez LLM-a).

Za svaki kandidat sa signalom `nadleznost` (`kolizije/kandidati-podzakonski.json`) koji ima važeću ocenu
`kolizija` ili `razlika-dopustena` sa `formalizabilno: true`, iz teksta se izdvajaju radnja i organi
(`kandidati_podzakonski.nadleznosti`) i generiše Lean modul: dve `Nadleznost` i dokaz `nespojivo` da nijedan
organ nije ovlašćen po obe odredbe. Da li su organi zaista različiti (a ne organ istog tela) je ocena, ne dokaz.

  python3 alati/lean_nadleznosti.py            → lean/SerbianLaw/Kolizije/Nadleznosti.lean + kolizije/lean-nadleznosti.json
  python3 alati/lean_nadleznosti.py --proveri  CI: pada ako generisani fajlovi nisu ažurni
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
import kandidati_podzakonski as kp  # noqa: E402
from lean_brojcani import OCENE_ZA_LEAN, lean_ime, lean_ref, lean_str, referenca, upisi_ili_proveri  # noqa: E402
from oceni_kandidate import korpus_tekstovi, norm_hash, ucitaj_ocene  # noqa: E402

LEAN = ROOT / "lean" / "SerbianLaw" / "Kolizije" / "Nadleznosti.lean"
REGISTAR = ROOT / "kolizije" / "lean-nadleznosti.json"


def izdvoj() -> list[dict]:
    kand = json.loads(kp.IZLAZ.read_text(encoding="utf-8"))["kandidati"]
    ocene = ucitaj_ocene()
    izbor = [k for k in kand if "nadleznost" in k["signali"] and ocene.get(k["id"], {}).get("formalizabilno")
             and ocene[k["id"]]["ocena"] in OCENE_ZA_LEAN]
    stavovi, akti = korpus_tekstovi({k[s]["id"] for k in izbor for s in ("prva", "druga")})
    out = []
    for k in sorted(izbor, key=lambda k: k["id"]):
        a, b = stavovi.get(k["prva"]["id"]), stavovi.get(k["druga"]["id"])
        if not a or not b or ocene[k["id"]].get("tekst_hash") != {
                k["prva"]["id"]: norm_hash(a["tekst"]), k["druga"]["id"]: norm_hash(b["tekst"])}:
            continue  # ocena ne važi za tekući tekst
        razlike = kp.razlika_nadleznosti(a["tekst"].lower(), b["tekst"].lower(), set())
        if not razlike:
            continue
        radnja, oa, ob = razlike[0]
        out.append({
            "id": k["id"], "ocena": ocene[k["id"]]["ocena"], "radnja": radnja,
            "prva": referenca(k["prva"]["id"], k["prva"]["verzija"], a["tekst"]) | {"organi": oa},
            "druga": referenca(k["druga"]["id"], k["druga"]["verzija"], b["tekst"]) | {"organi": ob},
            "dokaz": f"SerbianLaw.Kolizije.Nadleznosti.{lean_ime(k['id'])}.nespojivo",
            "naziv_prve": akti[a["akt"]]["naziv"], "naziv_druge": akti[b["akt"]]["naziv"],
        })
    return out


def lean_modul(parovi: list[dict]) -> str:
    def nadleznost(ime: str, p: dict, s: str) -> str:
        organi = ", ".join(lean_str(o) for o in p[s]["organi"])
        return f"def {ime} : Nadleznost := {{ radnja := {lean_str(p['radnja'])}, organi := [{organi}] }}"

    l = ["-- GENERISANO: python3 alati/lean_nadleznosti.py (ne menjati ručno)",
         "import SerbianLaw.Osnove.Granica",
         "",
         "/-!",
         "# Nadležnosti: ko odlučuje po zakonu, a ko po podzakonskom aktu",
         "",
         "Radnja i organi su izdvojeni iz teksta odredaba. `nespojivo` dokazuje da nijedan organ nije ovlašćen po",
         "obe odredbe. Da navedeni organi nisu delovi istog tela je LLM ocena (`kolizije/ocene-llm.json`), ne dokaz.",
         "-/",
         "",
         "namespace SerbianLaw.Kolizije.Nadleznosti",
         "",
         "open SerbianLaw",
         ""]
    for p in parovi:
        n = lean_ime(p["id"])
        l += [f"namespace {n}",
              "",
              f"/-- {p['naziv_prve']}, čl. {p['prva']['clan']} st. {p['prva']['stav']}. -/",
              f"def refPrve : Referenca := {lean_ref(p['prva'])}",
              f"/-- {p['naziv_druge']}, čl. {p['druga']['clan']} st. {p['druga']['stav']}. -/",
              f"def refDruge : Referenca := {lean_ref(p['druga'])}",
              nadleznost("prva", p, "prva"),
              nadleznost("druga", p, "druga"),
              "",
              "theorem nespojivo : ∀ o, ¬ (prva.ovlascen o = true ∧ druga.ovlascen o = true) :=",
              "  Nadleznost.nespojive_tacna (by decide)",
              f"end {n}",
              ""]
    return "\n".join(l + ["end SerbianLaw.Kolizije.Nadleznosti", ""])


def registar(parovi: list[dict]) -> str:
    return json.dumps({
        "generisano_alatom": "alati/lean_nadleznosti.py",
        "napomena": "Lean potvrđuje da nijedan navedeni organ nije ovlašćen po obe odredbe; da je reč o koliziji je LLM ocena.",
        "parovi": [{k: v for k, v in p.items() if not k.startswith("naziv_")} for p in parovi],
    }, ensure_ascii=False, indent=1) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--proveri", action="store_true", help="samo proveri da su generisani fajlovi ažurni")
    a = ap.parse_args(argv)
    parovi = izdvoj()
    r = upisi_ili_proveri({LEAN: lean_modul(parovi), REGISTAR: registar(parovi)}, a.proveri, "alati/lean_nadleznosti.py")
    if not a.proveri:
        print(f"{len(parovi)} parova nadležnosti → {LEAN.relative_to(ROOT)}, {REGISTAR.relative_to(ROOT)}", file=sys.stderr)
    return r


if __name__ == "__main__":
    sys.exit(main())
