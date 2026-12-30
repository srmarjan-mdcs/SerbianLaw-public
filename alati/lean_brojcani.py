#!/usr/bin/env python3
"""Korak 3 detekcije kolizija: Lean za brojčane kandidate (bez LLM-a).

Za svaki kandidat iz `kolizije/kandidati-korpus.json` i `kolizije/kandidati-podzakonski.json` koji ima važeću ocenu (`kolizije/ocene-llm.json`)
sa `formalizabilno: true` i ocenom `razlika-dopustena` ili `kolizija`, i čiju razliku brojčani signal
izdvaja iz teksta (ista veličina u istom kontekstu, različita vrednost), generiše se Lean modul sa:

  * referencama na obe odredbe (akt, član, stav, verzija, heš teksta),
  * vrednostima kako ih izdvaja `kandidati_korpus.kolicine` (trajanje u 1/16 dana, ostalo u stotim delovima),
  * teoremom `razlicito` (dokaz `decide`) da se skupovi vrednosti zaista razlikuju,
  * granicama (`Granica`: „najmanje“, „najviše“, „tačno“) kad ih tekst jednoznačno kaže ili kad su izabrane u
    `kolizije/granice-izbor.json`, i teoremom `primer`: konkretna vrednost koju jedna odredba dopušta, a druga ne;
    uz to `uklopljeno` (sve što dopušta druga dopušta i prva, ili obrnuto) ili `nespojivo` (nema zajedničke vrednosti),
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
IZBOR = ROOT / "kolizije" / "granice-izbor.json"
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


# --------------------------------------------------------------------------- granice

_NAJMANJE = re.compile(r"(?:najmanje|ne može(?: da)? bit[iu]? (?:kraći|manji|manja|niža|niži|kraća) od|ne kraći od|ne manje od)"
                       r"(?: u visini)?(?: od)?$")
_NAJVISE = re.compile(r"(?:u roku(?: od)?|najkasnije|najdocnije|najduže|najviše|\bdo(?: navršenih)?|ne duž[ei] od)$")
_TACNO = re.compile(r"(?:u visini(?: od)?|u iznosu(?: od)?|prosečne zarade u prethodn(?:a|ih)|u pisanom obliku,)$")
_ILI_VISE = re.compile(r"^\s*(?:%\s*)?ili više")
# oblik uz 1, uz 2–4 i uz ostale brojeve
NAZIV_JEDINICE = {"dan": ("dan", "dana", "dana"), "mesec": ("mesec", "meseca", "meseci"),
                  "godina": ("godina", "godine", "godina"), "radni dan": ("radni dan", "radna dana", "radnih dana"),
                  "sat": ("sat", "sata", "sati"), "dinar": ("dinar", "dinara", "dinara"), "evro": ("evro", "evra", "evra")}


def broj_sa_jedinicom(n: Fraction, jed: str) -> str:
    broj = kk.fmt(float(n))
    if jed == "%":
        return f"{broj}%"
    oblik = (0 if n % 10 == 1 and n % 100 != 11 else
             1 if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else 2)
    return f"{broj} {NAZIV_JEDINICE[jed][oblik]}"


def smerovi(tekst: str, kljuc: tuple[str, str]) -> list[tuple[str | None, float, str]]:
    """[(smer, vrednost u jedinici iz teksta, jedinica)] za veličine sa ključem iz `kandidati_korpus.kolicine`."""
    out = []
    for jed, r in kk._KOL:
        if kk.osnovna_jedinica(jed) != kljuc[0]:
            continue
        for m in r.finditer(tekst):
            reci = [w for w in m.group(2).lower().split() if w not in kk._STOP][:3]
            if " ".join(kk._koren(w) for w in reci) != kljuc[1]:
                continue
            pre = " ".join(tekst[max(0, m.start() - 80):m.start()].split())
            smer = ("najmanje" if _NAJMANJE.search(pre) or _ILI_VISE.match(m.group(2)) else
                    "najvise" if _NAJVISE.search(pre) else "tacno" if _TACNO.search(pre) else None)
            out.append((smer, kk._broj(m.group(1)), jed))
    return out


def granica(tekst: str, kljuc: tuple[str, str], izbor: dict | None) -> dict | None:
    """{smer, vrednosti (skalirane), jed} ili None kad tekst ne određuje jednu granicu."""
    nadjeno = smerovi(tekst, kljuc)
    if izbor:
        jedinice = {j for _s, v, j in nadjeno if v in izbor["vrednosti"]}
        if not set(izbor["vrednosti"]) <= {v for _s, v, _j in nadjeno} or len(jedinice) != 1:
            raise ValueError(f"granice-izbor.json: vrednosti {izbor['vrednosti']} nisu u tekstu: {tekst[:80]}")
        smer, vrednosti, jed = izbor["smer"], izbor["vrednosti"], next(iter(jedinice))
    else:
        if len(set(nadjeno)) != 1 or nadjeno[0][0] is None:
            return None
        smer, v, jed = nadjeno[0]
        vrednosti = [v]
    skal = [ceo_broj(v * kk.DANA.get(jed, 1.0), kljuc[0]) for v in vrednosti]
    return None if None in skal else {"smer": smer, "vrednosti": skal, "jed": jed}


def opseg(g: dict) -> tuple[int, int | None]:
    v = g["vrednosti"]
    return {"najmanje": (v[0], None), "najvise": (0, v[0]), "tacno": (v[0], v[0]), "izmedju": (v[0], v[-1])}[g["smer"]]


def dopusta(g: dict, x: int) -> bool:
    od, do = opseg(g)
    return od <= x and (do is None or x <= do)


def uklopljena(a: dict, b: dict) -> bool:
    (ad, ag), (bd, bg) = opseg(a), opseg(b)
    return bd <= ad and (bg is None or (ag is not None and ag <= bg))


def nespojive(a: dict, b: dict) -> bool:
    (ad, ag), (bd, bg) = opseg(a), opseg(b)
    return (ag is not None and ag < bd) or (bg is not None and bg < ad)


def uporedi(a: dict, b: dict) -> dict | None:
    """Odnos i primer: vrednost koju jedna odredba dopušta, a druga ne (prvo ona koju prva, viša, zabranjuje)."""
    jed = a["jed"] if a["jed"] == b["jed"] else "dan"
    korak = ceo_broj(kk.DANA.get(jed, 1.0), kk.osnovna_jedinica(jed))
    ivice = [i for g in (b, a) for i in opseg(g) if i is not None]
    probe = [x for i in ivice for x in (i, i + korak, i - korak) if x > 0]
    # vrednost odmah posle kraće granice je najjasniji primer („deveti dan“), zato najmanja koja zadovoljava uslov
    for sme, ne_sme, strana in ((b, a, "druga"), (a, b, "prva")):
        dobre = [x for x in probe if dopusta(sme, x) and not dopusta(ne_sme, x)]
        if dobre:
            x = max(dobre) if sme["smer"] == "najvise" and ne_sme["smer"] == "najmanje" else min(dobre)
            return {"odnos": "nespojive" if nespojive(a, b) else "druga-uklopljena" if uklopljena(b, a) else
                    "prva-uklopljena" if uklopljena(a, b) else "ukrstene",
                    "primer": {"vrednost": x, "dopusta": strana,
                               "tekst": broj_sa_jedinicom(Fraction(x, korak), jed)}}
    return None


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
    rucno = json.loads(IZBOR.read_text(encoding="utf-8"))["izbor"]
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
        r = rucno.get(k["id"], {})
        ga = granica(a["tekst"].lower(), (jed, ctx), r.get("prva"))
        gb = granica(b["tekst"].lower(), (jed, ctx), r.get("druga"))
        poredjenje = uporedi(ga, gb) if ga and gb else None
        out.append({
            "id": k["id"], "ocena": o["ocena"], "pravilo": o["pravilo"],
            "jedinica": jed, "skala": SKALA.get(jed, SKALA_OSTALO),
            "kontekst": kk.fraza_konteksta(a["tekst"].lower(), jed, ctx),
            "prva": referenca(k["prva"]["id"], k["prva"]["verzija"], a["tekst"]) | {"vrednosti": va},
            "druga": referenca(k["druga"]["id"], k["druga"]["verzija"], b["tekst"]) | {"vrednosti": vb},
            "dokaz": f"SerbianLaw.Kolizije.Brojcani.{lean_ime(k['id'])}."
                     f"{'primer' if poredjenje else 'razlicito'}",
            "naziv_prve": akti[a["akt"]]["naziv"], "naziv_druge": akti[b["akt"]]["naziv"],
        } | ({"granice": {"prva": ga, "druga": gb, **({"uslov": r["uslov"]} if r.get("uslov") else {}), **poredjenje}}
             if poredjenje else {}))
    return out


def lean_granica(g: dict) -> str:
    return f".{g['smer']} " + " ".join(str(v) for v in g["vrednosti"])


def lean_granice(g: dict) -> list[str]:
    p = g["primer"]
    sme, ne_sme = ("prva", "druga") if p["dopusta"] == "prva" else ("druga", "prva")
    out = [f"def prva : Granica := {lean_granica(g['prva'])}",
           f"def druga : Granica := {lean_granica(g['druga'])}",
           f"/-- {p['tekst']}{' (' + g['uslov'] + ')' if g.get('uslov') else ''}: {sme} odredba dopušta, {ne_sme} ne. -/",
           f"theorem primer : {sme}.dopusta {p['vrednost']} = true ∧ {ne_sme}.dopusta {p['vrednost']} = false := by decide"]
    if g["odnos"] == "nespojive":
        out.append("theorem nespojivo : ∀ x, ¬ (prva.dopusta x = true ∧ druga.dopusta x = true) :=\n"
                   "  Granica.nespojive_tacna (by decide)")
    elif g["odnos"] in ("druga-uklopljena", "prva-uklopljena"):
        u, s = ("druga", "prva") if g["odnos"] == "druga-uklopljena" else ("prva", "druga")
        out.append(f"theorem uklopljeno : ∀ x, {u}.dopusta x = true → {s}.dopusta x = true :=\n"
                   "  Granica.uklopljena_tacna (by decide)")
    return out


def lean_modul(parovi: list[dict]) -> str:
    l = ["-- GENERISANO: python3 alati/lean_brojcani.py (ne menjati ručno)",
         "import SerbianLaw.Osnove.Akt",
         "import SerbianLaw.Osnove.Kolizija",
         "import SerbianLaw.Osnove.Granica",
         "",
         "/-!",
         "# Brojčani kandidati kolizija",
         "",
         "Za svaki par odredbi sa istom veličinom u istom kontekstu (rok, prag, iznos) Lean proverava",
         "da se izdvojene vrednosti razlikuju (`razlicito`, dokaz `decide`). Trajanje je u 1/16 dana",
         "(mesec = 487/16 dana, godina = 5844/16), ostale veličine u stotim delovima jedinice.",
         "Gde tekst određuje granicu, `primer` je vrednost koju jedna odredba dopušta, a druga ne, a `uklopljeno`",
         "odnosno `nespojivo` govori o svim vrednostima (`Osnove/Granica.lean`).",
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
              *(lean_granice(p["granice"]) if p.get("granice") else []),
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
                     "Vrednosti: trajanje u 1/16 dana, ostalo u stotim delovima jedinice. "
                     "granice.primer: vrednost koju jedna odredba dopušta, a druga ne (teorema `primer`)."),
        "parovi": [{k: v for k, v in p.items() if not k.startswith("naziv_")} for p in parovi],
    }, ensure_ascii=False, indent=1) + "\n"


def upisi_ili_proveri(ciljevi: dict[Path, str], proveri: bool, alat: str) -> int:
    """Upisuje generisane fajlove, ili (uz `proveri`) samo javlja koji nisu ažurni."""
    if not proveri:
        for p, t in ciljevi.items():
            p.write_text(t, encoding="utf-8", newline="\n")
        return 0
    zastareli = [str(p.relative_to(ROOT)) for p, t in ciljevi.items()
                 if not p.exists() or p.read_text(encoding="utf-8") != t]
    if zastareli:
        print(f"Nisu ažurni (pokreni python3 {alat}):", ", ".join(zastareli), file=sys.stderr)
    return 1 if zastareli else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--proveri", action="store_true", help="samo proveri da su generisani fajlovi ažurni")
    a = ap.parse_args(argv)
    parovi = izdvoj()
    r = upisi_ili_proveri({LEAN: lean_modul(parovi), REGISTAR: registar(parovi)}, a.proveri, "alati/lean_brojcani.py")
    if not a.proveri:
        print(f"{len(parovi)} brojčanih parova, {sum('granice' in p for p in parovi)} sa granicama → "
              f"{LEAN.relative_to(ROOT)}, {REGISTAR.relative_to(ROOT)}", file=sys.stderr)
    return r


if __name__ == "__main__":
    sys.exit(main())
