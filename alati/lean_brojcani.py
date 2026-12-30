#!/usr/bin/env python3
"""Korak 3 detekcije kolizija: Lean za brojčane kandidate (bez LLM-a).

Za svaki kandidat iz `kolizije/kandidati-korpus.json` i `kolizije/kandidati-podzakonski.json` koji ima važeću ocenu (`kolizije/ocene-llm.json`)
sa `formalizabilno: true` i ocenom `razlika-dopustena` ili `kolizija`, i čiju razliku brojčani signal
izdvaja iz teksta (ista veličina u istom kontekstu, različita vrednost), generiše se Lean modul sa:

  * referencama na obe odredbe (akt, član, stav, verzija, heš teksta),
  * vrednostima kako ih izdvaja `kandidati_korpus.kolicine` (trajanje u 1/16 dana, ostalo u stotim delovima),
  * teoremom `razlicito` (dokaz `decide`) da se skupovi vrednosti zaista razlikuju,
  * pravilom koje razliku razrešava prema oceni (lex specialis / posterior / superior; `none` za izuzetak).

Lean potvrđuje samo da razlika POSTOJI u izdvojenim vrednostima; da je dopuštena (pravilo) je ocena, ne dokaz.

  python3 alati/lean_brojcani.py            → lean/SerbianLaw/Kolizije/Brojcani.lean + kolizije/lean-brojcani.json
  python3 alati/lean_brojcani.py --proveri  CI: pada ako generisani fajlovi nisu ažurni
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
import kandidati_korpus as kk  # noqa: E402
from oceni_kandidate import FAJLOVI_KORPUSA, korpus_tekstovi, norm_hash, ucitaj_ocene  # noqa: E402

LEAN = ROOT / "lean" / "SerbianLaw" / "Kolizije" / "Brojcani.lean"
REGISTAR = ROOT / "kolizije" / "lean-brojcani.json"
OCENE_ZA_LEAN = ("razlika-dopustena", "kolizija")
PRAVILA = {"lex specialis": "some .lexSpecialis", "lex posterior": "some .lexPosterior",
           "lex superior": "some .lexSuperior"}
# celobrojni zapis vrednosti: trajanje u 1/16 dana (mesec = 365,25/12 = 30,4375 dana je tačno 487/16),
# ostale jedinice u stotim delovima (procenat sa dve decimale, iznos u parama)
SKALA = {"trajanje": 16}
SKALA_OSTALO = 100


def ceo_broj(v: float, jed: str) -> int | None:
    x = Fraction(v).limit_denominator(10_000) * SKALA.get(jed, SKALA_OSTALO)
    return int(x) if x.denominator == 1 else None


def referenca(stav_id: str, verzija: str, tekst: str) -> dict:
    m = re.match(r"^(?P<akt>[^/]+)(?:/izm-[^/]+)?/(?:cl-)?(?P<clan>[^/]+)/st-(?P<stav>\d+)(?:/t-(?P<tacka>\d+))?$", stav_id)
    # tačka i odeljak akta bez članova zadržavaju prefiks („tac-3“), da se ne pomešaju sa članom 3
    if not m:
        raise ValueError(f"neočekivan oblik oznake: {stav_id}")
    return {"id": stav_id, "akt": m["akt"], "clan": m["clan"], "stav": int(m["stav"]),
            "tacka": int(m["tacka"] or 0), "verzija": verzija, "tekst_hash": norm_hash(tekst)[:12]}


def lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def lean_ref(r: dict) -> str:
    return (f"{{ akt := {lean_str(r['akt'])}, clan := {lean_str(r['clan'])}, stav := {r['stav']}, "
            f"tacka := {r['tacka']}, verzija := {lean_str(r['verzija'])}, tekstHash := some {lean_str(r['tekst_hash'])} }}")


def lean_ime(kid: str) -> str:
    return kid.replace("-", "_")


def izdvoj() -> list[dict]:
    kand = [k for ime in FAJLOVI_KORPUSA
            for k in json.loads((ROOT / "kolizije" / ime).read_text(encoding="utf-8"))["kandidati"]]
    ocene = ucitaj_ocene()
    izbor = [k for k in kand if ocene.get(k["id"], {}).get("formalizabilno")
             and ocene[k["id"]]["ocena"] in OCENE_ZA_LEAN]
    stavovi, akti = korpus_tekstovi({k[s]["id"] for k in izbor for s in ("prva", "druga")})
    out = []
    for k in sorted(izbor, key=lambda k: k["id"]):
        o = ocene[k["id"]]
        a, b = stavovi.get(k["prva"]["id"]), stavovi.get(k["druga"]["id"])
        if not a or not b:
            continue
        if o.get("tekst_hash") != {k["prva"]["id"]: norm_hash(a["tekst"]), k["druga"]["id"]: norm_hash(b["tekst"])}:
            continue  # ocena ne važi za tekući tekst
        ka, kb = kk.kolicine(a["tekst"].lower()), kk.kolicine(b["tekst"].lower())
        razlike = [key for key in sorted(set(ka) & set(kb)) if not kk.iste_vrednosti(ka[key], kb[key], key[0])]
        if not razlike:
            continue  # razlika nije u brojčanom signalu (npr. samo modalnost)
        jed, ctx = razlike[0]
        va = [ceo_broj(v, jed) for v in ka[(jed, ctx)]]
        vb = [ceo_broj(v, jed) for v in kb[(jed, ctx)]]
        if None in va or None in vb:
            continue  # vrednost nije ceo broj u skali: Lean bi je zaokružio
        va, vb = sorted(va), sorted(vb)
        if va == vb:
            continue
        out.append({
            "id": k["id"], "ocena": o["ocena"], "pravilo": o["pravilo"],
            "jedinica": jed, "skala": SKALA.get(jed, SKALA_OSTALO),
            "kontekst": kk.fraza_konteksta(a["tekst"].lower(), jed, ctx),
            "prva": referenca(k["prva"]["id"], k["prva"]["verzija"], a["tekst"]) | {"vrednosti": va},
            "druga": referenca(k["druga"]["id"], k["druga"]["verzija"], b["tekst"]) | {"vrednosti": vb},
            "dokaz": f"SerbianLaw.Kolizije.Brojcani.{lean_ime(k['id'])}.razlicito",
            "naziv_prve": akti[a["akt"]]["naziv"], "naziv_druge": akti[b["akt"]]["naziv"],
        })
    return out


def lean_modul(parovi: list[dict]) -> str:
    l = ["-- GENERISANO: python3 alati/lean_brojcani.py (ne menjati ručno)",
         "import SerbianLaw.Osnove.Akt",
         "import SerbianLaw.Osnove.Kolizija",
         "",
         "/-!",
         "# Brojčani kandidati kolizija",
         "",
         "Za svaki par odredbi sa istom veličinom u istom kontekstu (rok, prag, iznos) Lean proverava",
         "da se izdvojene vrednosti razlikuju (`razlicito`, dokaz `decide`). Trajanje je u 1/16 dana",
         "(mesec = 487/16 dana, godina = 5844/16), ostale veličine u stotim delovima jedinice.",
         "`pravilo` je pravilo koje razliku razrešava prema LLM oceni (`kolizije/ocene-llm.json`): to NIJE dokaz.",
         "-/",
         "",
         "namespace SerbianLaw.Kolizije.Brojcani",
         "",
         "open SerbianLaw",
         "",
         "structure BrojcaniPar where",
         "  prva : Referenca",
         "  druga : Referenca",
         "  /-- Jedinica posle skaliranja (`trajanje` u 1/16 dana; ostalo u stotim delovima). -/",
         "  jedinica : String",
         "  vrednostiPrve : List Nat",
         "  vrednostiDruge : List Nat",
         "  /-- Pravilo koje razrešava razliku po oceni; `none` = izričit izuzetak ili bez pravila. -/",
         "  pravilo : Option Pravilo",
         "  deriving Repr",
         ""]
    for p in parovi:
        n = lean_ime(p["id"])
        l += [f"namespace {n}",
              "",
              f"/-- {p['id']}: {p['naziv_prve']}, čl. {p['prva']['clan']} st. {p['prva']['stav']} ↔ "
              f"{p['naziv_druge']}, čl. {p['druga']['clan']} st. {p['druga']['stav']} ({p['kontekst']}). -/",
              "def par : BrojcaniPar where",
              f"  prva := {lean_ref(p['prva'])}",
              f"  druga := {lean_ref(p['druga'])}",
              f"  jedinica := {lean_str(p['jedinica'])}",
              f"  vrednostiPrve := {p['prva']['vrednosti']}",
              f"  vrednostiDruge := {p['druga']['vrednosti']}",
              f"  pravilo := {PRAVILA.get(p['pravilo'], 'none')}",
              "",
              "theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide",
              f"end {n}",
              ""]
    l += ["/-- Svi brojčani parovi, za izvoz i proveru. -/",
          "def svi : List BrojcaniPar := ["
          + ", ".join(f"{lean_ime(p['id'])}.par" for p in parovi) + "]",
          "",
          "end SerbianLaw.Kolizije.Brojcani", ""]
    return "\n".join(l)


def registar(parovi: list[dict]) -> str:
    return json.dumps({
        "generisano_alatom": "alati/lean_brojcani.py",
        "napomena": ("Lean potvrđuje da se izdvojene vrednosti razlikuju; pravilo razrešavanja je iz LLM ocene. "
                     "Vrednosti: trajanje u 1/16 dana, ostalo u stotim delovima jedinice."),
        "parovi": [{k: v for k, v in p.items() if not k.startswith("naziv_")} for p in parovi],
    }, ensure_ascii=False, indent=1) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--proveri", action="store_true", help="samo proveri da su generisani fajlovi ažurni")
    a = ap.parse_args(argv)
    parovi = izdvoj()
    ciljevi = {LEAN: lean_modul(parovi), REGISTAR: registar(parovi)}
    if a.proveri:
        zastareli = [str(p.relative_to(ROOT)) for p, t in ciljevi.items()
                     if not p.exists() or p.read_text(encoding="utf-8") != t]
        if zastareli:
            print("Nisu ažurni (pokreni python3 alati/lean_brojcani.py):", ", ".join(zastareli), file=sys.stderr)
            return 1
        return 0
    for p, t in ciljevi.items():
        p.write_text(t, encoding="utf-8", newline="\n")
    print(f"{len(parovi)} brojčanih parova → {LEAN.relative_to(ROOT)}, {REGISTAR.relative_to(ROOT)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
