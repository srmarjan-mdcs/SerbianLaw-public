#!/usr/bin/env python3
"""Korak 1 detekcije kolizija: podzakonski akt ↔ zakon na osnovu kog je donet (lex superior).

`kandidati_korpus.py` poredi zakone međusobno i sa Ustavom. Ovde se svaka odredba podzakonskog akta poredi
samo sa odredbama akata iz njegovog osnova donošenja (`meta.json → osnov_donosenja`), jer upravo njih
podzakonski akt sprovodi i ne sme da menja (čl. 195 Ustava).

  1. Sličnost: TF-IDF; za svaki stav podzakonskog akta do SUSEDA najsličnijih stavova osnova (kosinus ≥ PRAG),
     a zadržavaju se najviše MAKS_PAROVA para sa signalom.
  2. Signal:
       * `vrednost`: ista veličina u istom kontekstu, različit broj. Preskače se ako je ista veličina sa istim
         brojem već nađena u sličnijem (ili jednako sličnom) stavu zakona: tada se akt slaže sa zakonom,
         a manje sličan stav uređuje nešto drugo;
       * `vrednost-siri`: kosinus ≥ PRAG_SIRI i ista jedinica bez ijedne zajedničke vrednosti, bez istog konteksta;
       * `modalnost`: kosinus ≥ PRAG_SIRI, a samo jedna odredba sadrži zabranu.
  3. Van pretrage: uslovi radnog iskustva za radna mesta, osnivački akti privrednih društava prema Zakonu o
     privrednim društvima (rokovi su dispozitivni) i odluke o raspisivanju referenduma (sadrže tekst Ustava).

Strana `prva` je viši akt, `druga` podzakonski. Oznake i ocene rade isto kao za `kandidati-korpus.json`.
Izlaz: `kolizije/kandidati-podzakonski.json`.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
import kandidati_korpus as kk  # noqa: E402

IZLAZ = ROOT / "kolizije" / "kandidati-podzakonski.json"
PRAG = 0.35
PRAG_SIRI = 0.6
SUSEDA = 5
MAKS_DUZINA = 6000  # znakova; duži „stavovi“ su tabele i prilozi

MAKS_PAROVA = 2  # po stavu podzakonskog akta: dalji susedi istog stava su isti nalaz prema manje sličnom stavu

# širi spisak nego `kandidati_korpus._ZABRANA`: podzakonski akt istu zabranu često kaže drugim rečima
_ZABRANA = re.compile(r"\b(?:ne može|ne mogu|ne sme|ne smeju|nije duž(?:an|na|no)|nisu dužn[ie]|"
                      r"nema(?:ju)? (?:pravo|obavezu)|nije obavez(?:an|na|no)|nisu obavezn[ie]|"
                      r"nije dozvoljen[ao]?|nisu dozvoljen[ie]|zabranjen(?:[aoie])?|zabranjuje se)\b")
_REFERENDUM = re.compile(r"referendum", re.I)
_OSNIVACKI = re.compile(r"osnivačk|osnivanj", re.I)


def signal(a: str, b: str, slicnost: float, potvrdjeno: set) -> tuple[str | None, list]:
    """Signal neslaganja stava zakona `a` i podzakonskog akta `b` (mala slova); `potvrdjeno` pamti veličine
    podzakonskog stava koje su se već složile sa sličnijim stavom zakona, i ovde se dopunjava."""
    ka, kb = kk.kolicine(a), kk.kolicine(b)
    if a == b:
        potvrdjeno.update(kb)
        return None, []
    razlike = []
    for key in sorted(set(ka) & set(kb)):
        if kk.iste_vrednosti(ka[key], kb[key], key[0]):
            potvrdjeno.add(key)
        elif key not in potvrdjeno:
            razlike.append((key, ka[key], kb[key], kk.fraza_konteksta(a, *key)))
    if razlike:
        return "vrednost", razlike
    if slicnost < PRAG_SIRI:
        return None, []
    if not (set(ka) & set(kb) & potvrdjeno):
        ja, jb = defaultdict(set), defaultdict(set)
        for (j, _c), v in ka.items():
            ja[j] |= v
        for (j, _c), v in kb.items():
            jb[j] |= v
        siri = [((j, ""), ja[j], jb[j], "ista jedinica" if j == "trajanje" else j) for j in sorted(set(ja) & set(jb))
                if not (ja[j] & jb[j]) and not kk.iste_vrednosti(ja[j], jb[j], j)]
        if siri:
            return "vrednost-siri", siri
    if bool(_ZABRANA.search(a)) != bool(_ZABRANA.search(b)):
        return "modalnost", []
    return None, []


def ucitaj(ogranici: set[str] | None = None):
    """(akti, viši: {akt: [(oznaka, tekst)]}, podzakonski: {akt: ([(oznaka, tekst)], [osnov])}, izuzeto)."""
    akti, visi, podz, izuzeto = {}, {}, {}, Counter()
    for meta_path in sorted((ROOT / "propisi").glob("**/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if ogranici and meta["id"] not in ogranici:
            continue
        podzakonski = "podzakonski" in meta_path.relative_to(ROOT / "propisi").parts[:1]
        if podzakonski:
            osnov = [o["akt"] for o in meta.get("osnov_donosenja") or [] if o.get("akt")]
            razlog = ("medjunarodni" if "MEĐUNARODNI UGOVORI" in (meta.get("oblast") or []) else
                      "bez-osnova" if not osnov else
                      "referendum" if _REFERENDUM.search(meta["naziv"]) else None)
            if razlog:
                izuzeto[razlog] += 1
                continue
        elif kk.razlog_izuzimanja(meta):
            continue
        cl = json.loads((meta_path.parent / "clanovi.json").read_text(encoding="utf-8"))
        odredbe = [(i, t) for i, t in kk.odredbe_akta(cl["clanovi"])[0] if len(t) <= MAKS_DUZINA]
        gl = meta.get("sluzbeni_glasnik") or []
        akti[meta["id"]] = {"id": meta["id"], "naziv": meta["naziv"], "oblast": kk.oblast_akta(meta_path)
                            if not podzakonski else meta_path.relative_to(ROOT / "propisi").parts[1],
                            "naziv_oblasti": kk.naziv_oblasti(meta),
                            "datum": max((g.get("datum_objave") or "" for g in gl), default=""),
                            "verzija": meta["verzija"]["zakljucno_sa"]}
        if podzakonski:
            podz[meta["id"]] = (odredbe, osnov)
        else:
            visi[meta["id"]] = odredbe
    return akti, visi, podz, dict(sorted(izuzeto.items()))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--akti", help="samo ovi akti (zarezom), za testove")
    ap.add_argument("--izlaz", type=Path, default=IZLAZ)
    a = ap.parse_args(argv)
    if a.akti and a.izlaz == IZLAZ:
        ap.error("--akti zahteva --izlaz (inače bi delimičan rezultat prepisao kolizije/kandidati-podzakonski.json)")

    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import normalize

    akti, visi, podz, izuzeto = ucitaj(set(a.akti.split(",")) if a.akti else None)
    odredbe: list[tuple[str, str]] = []
    opseg = {}
    for i, o in [*visi.items(), *((i, o) for i, (o, _z) in podz.items())]:
        opseg[i] = (len(odredbe), len(odredbe) + len(o))
        odredbe += o
    X = normalize(TfidfVectorizer(lowercase=True, min_df=2 if not a.akti else 1, max_df=0.05 if not a.akti else 1.0,
                                  ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"(?u)\b\w\w+\b",
                                  dtype=np.float64).fit_transform(t.lower() for _i, t in odredbe)).tocsr()

    odbaceno, kandidati, poredjeno = Counter(), [], 0
    for pid, (pod_odredbe, osnov) in podz.items():
        zi = [i for z in dict.fromkeys(osnov) if z in visi for i in range(*opseg[z])]
        if not zi or not pod_odredbe:
            continue
        poredjeno += 1
        od, do = opseg[pid]
        S = np.round((X[od:do] @ X[zi].T).toarray(), 9)
        for r in range(do - od):
            idx = np.flatnonzero(S[r] >= PRAG)
            idx = idx[np.lexsort((idx, -S[r, idx]))][:SUSEDA]
            pod_id, pod_tekst = odredbe[od + r]
            potvrdjeno: set = set()
            nadjeno = 0
            for q in idx.tolist():
                zak_id, zak_tekst = odredbe[zi[q]]
                sl = round(float(S[r, q]), 4)
                sig, razlike = signal(zak_tekst.lower(), pod_tekst.lower(), sl, potvrdjeno)
                if not sig:
                    continue
                if nadjeno == MAKS_PAROVA:
                    odbaceno["dalji-sused"] += 1
                    continue
                ai, aj = akti[zak_id.split("/", 1)[0]], akti[pid]
                if kk._ISKUSTVO.search(zak_tekst) and kk._ISKUSTVO.search(pod_tekst):
                    odbaceno["iskustvo"] += 1
                    continue
                if ai["id"] == "zakon-o-privrednim-drustvima" and _OSNIVACKI.search(aj["naziv"]):
                    odbaceno["osnivacki-akt"] += 1
                    continue
                nadjeno += 1
                kandidati.append({
                    "id": kk.oznaka_kandidata(zak_id, pod_id),
                    "odnos": "vertikalni",
                    "pravilo": "lex superior",
                    "noviji": (None if not ai["datum"] or not aj["datum"] or ai["datum"] == aj["datum"]
                               else (ai if ai["datum"] > aj["datum"] else aj)["id"]),
                    "oblast": aj["oblast"],
                    "oblasti": sorted({ai["oblast"], aj["oblast"]}),
                    "signali": [sig],
                    "slicnost": sl,
                    "opis": (kk.opis_vrednosti(razlike) if razlike else
                             "Modalnost: samo jedna od dve odredbe sadrži zabranu („ne može“, „zabranjeno je“)"),
                    "prva": {"id": zak_id, "verzija": ai["verzija"], "tekst_hash": kk.norm_hash(zak_tekst)},
                    "druga": {"id": pod_id, "verzija": aj["verzija"], "tekst_hash": kk.norm_hash(pod_tekst)},
                })
    kandidati.sort(key=lambda k: (k["oblast"], -k["slicnost"], k["id"]))
    out = {
        "generisano_alatom": "alati/kandidati_podzakonski.py",
        "metoda": "tfidf",
        "prag_slicnosti": PRAG,
        "obuhvat": {"podzakonskih_akata": poredjeno, "podzakonskih_stavova": sum(len(o) for o, _z in podz.values()),
                    "izuzeto_akata": izuzeto, "odbaceno_parova": dict(sorted(odbaceno.items()))},
        "po_oblasti": dict(sorted(Counter(k["oblast"] for k in kandidati).items())),
        "nazivi_oblasti": {akti[k["druga"]["id"].split("/", 1)[0]]["oblast"]:
                           akti[k["druga"]["id"].split("/", 1)[0]]["naziv_oblasti"] or k["oblast"] for k in kandidati},
        "napomena": "prva = viši akt iz osnova donošenja, druga = podzakonski akt; noviji = akt sa novijim brojem Sl. glasnika",
        "kandidati": kandidati,
    }
    a.izlaz.write_text(json.dumps(out, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{poredjeno} podzakonskih akata, {len(kandidati)} kandidata → {a.izlaz}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
