#!/usr/bin/env python3
"""Korak 1 detekcije kolizija nad CELIM korpusom: deterministički kandidati.

Za razliku od `kandidati_kolizija.py` (ručne teme za izborni pilot), ovde nema
ručnih tema ni mapa po zakonu:

  1. Obuhvat: matični zakoni i Ustav. Van pretrage su zakoni o potvrđivanju
     međunarodnih ugovora (tekst ugovora), budžeti / završni računi /
     finansijski planovi (godišnji iznosi se razlikuju po prirodi), zakoni o
     izmenama (već su u prečišćenim tekstovima) i kaznene odredbe (različite
     kazne u različitim zakonima nisu kolizija).
  2. Sličnost: za svaki stav najsličniji stavovi iz DRUGIH akata (TF-IDF nad
     rečima i parovima reči; ili bge-m3 vektori, `--vektori`).
  3. Signal: par postaje kandidat samo ako uz sličnost ima i konkretan signal
     neusklađenosti:
       * `vrednost`   – ista veličina u istom kontekstu („u roku od N dana od
                        dana prijema“), a različit broj (rok, prag, iznos, %);
       * `modalnost`  – jedna odredba dopušta/nalaže, druga zabranjuje
                        („može“ ↔ „ne može“, „dužan je“ ↔ „nije dužan“).
  4. Odnos iz modela hijerarhije: `vertikalni` (Ustav ↔ zakon, lex superior) ili
     `horizontalni` (zakon ↔ zakon: lex specialis / lex posterior; noviji akt
     po poslednjem broju Sl. glasnika).

Oznaka kandidata je stabilna (heš para odredbi), pa se ne menja kada se korpus
dopuni. Kandidat NIJE kolizija: ocenjuje se LLM-om (`oceni_kandidate.py`) i,
gde je formalizabilno, potvrđuje u Lean-u.

Izlaz: `kolizije/kandidati-korpus.json`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
from ingest import delovi_stava  # noqa: E402
IZLAZ = ROOT / "kolizije" / "kandidati-korpus.json"

PRAG_SLICNOSTI = 0.55      # TF-IDF kosinus; ispod toga stavovi retko uređuju isto pitanje
SUSEDA = 8                 # najsličnijih stavova iz drugih akata po stavu
MIN_DUZINA = 40            # znakova; kraći stavovi su naslovi, „Brisan je“ i sl.

# --------------------------------------------------------------------------- obuhvat

_VAN = [
    (re.compile(r"potvrđivanju"), "ratifikacija"),
    (re.compile(r"\bbudžet|završnom računu|finansijskom planu"), "budzet"),
    (re.compile(r"^zakon o (?:izmenama|dopunama|izmeni|dopuni)"), "izmene"),
    # pojedinačni finansijski akti u formi zakona (kredit, garancija, preuzimanje duga): ugovorni uslovi
    (re.compile(r"^zakon o (?:zaduživanju|davanju garancij|preuzimanju (?:dela )?obaveza|izmirenju|regulisanju (?:obaveza|odnosa|javnog duga))"
                r"|garancij\w* republike srbije"),
     "pojedinacni-finansijski"),
]


def razlog_izuzimanja(meta: dict) -> str | None:
    if meta["vrsta"] not in ("ustav", "zakon", "zakonik"):
        return "vrsta"
    if "MEĐUNARODNI UGOVORI" in (meta.get("oblast") or []):
        return "ratifikacija"
    naziv = meta["naziv"].lower()
    for r, razlog in _VAN:
        if r.search(naziv):
            return razlog
    return None


_KAZNENO_GLAVA = re.compile(r"kazn|prekršaj|privredn\w* prestup", re.I)
_KAZNENO_STAV = re.compile(r"kazniće se|novčan\w* kazn|kaznom zatvora|prekršaj|privredni prestup", re.I)
_PRELAZNO = re.compile(r"prelazn|završn", re.I)
# rokovi stupanja na snagu, primene i donošenja podzakonskih akata su svojstveni svakom zakonu
_ZAVRSNO_STAV = re.compile(r"stupa na snagu|primenjivaće se|podzakonsk\w* akt|doneće se u roku|uskladiti? .{0,80} u roku", re.I)


def kazneni(clan: dict, tekst: str) -> bool:
    return bool(_KAZNENO_GLAVA.search(clan.get("glava") or "") or _KAZNENO_STAV.search(tekst))


# --------------------------------------------------------------------------- signali

BROJEVI = {
    "jedan": 1, "jednog": 1, "jedne": 1, "jednu": 1, "jednom": 1, "dva": 2, "dve": 2, "dvа": 2, "tri": 3,
    "četiri": 4, "pet": 5, "šest": 6, "sedam": 7, "osam": 8, "devet": 9, "deset": 10, "jedanaest": 11,
    "dvanaest": 12, "trinaest": 13, "četrnaest": 14, "petnaest": 15, "šesnaest": 16, "sedamnaest": 17,
    "osamnaest": 18, "devetnaest": 19, "dvadeset": 20, "dvadeset i jedan": 21, "trideset": 30, "četrdeset": 40,
    "četrdeset pet": 45, "četrdeset i pet": 45, "pedeset": 50, "šezdeset": 60, "sedamdeset": 70, "osamdeset": 80,
    "devedeset": 90, "sto": 100, "sto dvadeset": 120, "sto osamdeset": 180, "dvesta": 200, "trista": 300,
    "trista šezdeset pet": 365,
}
_NUM = r"(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?|" + "|".join(sorted(BROJEVI, key=len, reverse=True)) + r")"
JEDINICE = {
    "dan": r"dan(?:a|e|i)?\b",
    "radni dan": r"radnih dana|radna dana|radni dan\b",
    "mesec": r"mesec(?:a|i|e)?\b",
    "godina": r"godin(?:a|e|u)\b",
    "sat": r"sat(?:a|i)?\b",
    "%": r"(?:%|odsto|procen(?:at|ta|ata))",
    "dinar": r"dinar(?:a|e)?\b",
    "evro": r"evra\b|evro\b",
}
# veličina i do 6 reči posle nje (kontekst: „od dana prijema rešenja“)
_KOL = [(j, re.compile(r"(?<![\w.,])" + _NUM + r"\s*\)?\s*(?:" + p + r")((?:\s+[\wčćšžđ]+){0,6})", re.I))
        for j, p in JEDINICE.items()]
_STOP = {"i", "a", "od", "do", "u", "na", "za", "se", "je", "su", "ili", "sa", "po", "pre", "posle", "kao", "ne",
         "koji", "koja", "koje", "ovog", "ovim", "tog", "tom", "to", "da", "pod", "nad", "iz", "o", "uz"}


def _broj(s: str) -> float:
    s = s.lower()
    if s in BROJEVI:
        return float(BROJEVI[s])
    return float(s.replace(".", "").replace(",", "."))


def _koren(r: str) -> str:
    return r[:5]


# Trajanje u danima: „tri meseca“, „90 dana“ i „godinu“ se porede kao ista veličina.
# Mesec i godina su prosečni (365,25 / 12), pa se vrednosti porede sa tolerancijom (TOLERANCIJA).
DANA = {"dan": 1.0, "mesec": 365.25 / 12, "godina": 365.25}
TOLERANCIJA = 0.02


def osnovna_jedinica(jed: str) -> str:
    return "trajanje" if jed in DANA else jed


def kolicine(tekst: str) -> dict[tuple[str, str], set[float]]:
    """{(jedinica, kontekst): {vrednosti}}; kontekst su korenovi reči posle veličine.

    Dani, meseci i godine su jedna jedinica, „trajanje“, sa vrednošću u danima."""
    out: dict[tuple[str, str], set[float]] = defaultdict(set)
    for jed, r in _KOL:
        for m in r.finditer(tekst):
            if jed in ("dan", "godina") and re.match(r"\d{4}$", m.group(1)):
                continue  # godina kalendara, ne trajanje
            reci = [w for w in m.group(2).lower().split() if w not in _STOP][:3]
            if not reci:
                continue
            v = _broj(m.group(1)) * DANA.get(jed, 1.0)
            out[(osnovna_jedinica(jed), " ".join(_koren(w) for w in reci))].add(round(v, 4))
    return out


def iste_vrednosti(a: set[float], b: set[float], jed: str = "trajanje") -> bool:
    """Isti skupovi vrednosti. Za trajanje do na TOLERANCIJU (1 mesec ≈ 30 dana, 12 meseci = 1 godina);
    za ostale jedinice (%, dinari, evri, sati, radni dani) samo tačna jednakost: 50 % ≠ 51 %."""
    if jed != "trajanje":
        return a == b
    if len(a) != len(b):
        return False
    return all(abs(x - y) <= TOLERANCIJA * max(abs(x), abs(y)) for x, y in zip(sorted(a), sorted(b)))


# --------------------------------------------------------------------------- filter iste materije
# Par sa signalom se odbacuje kad je očigledno da dve odredbe ne uređuju istu stvar. Pravila su izvedena iz
# ranijih ocena (kolizije/ocene-llm.json): od 511 kandidata odbacuju 263, od toga 256 „nije ista materija“,
# 7 „razlika dopuštena“ i nijednu koliziju.
#   * `interno`:   obe odredbe se odnose na akt iz svog zakona („rešenje iz stava 1. ovog člana“), pa su to
#                  dva različita rešenja ili postupka, svaki po svom zakonu;
#   * `inspekcija`: obe navode inspektora, a različitog („turističkog“ ↔ „vodnog“);
#   * `iskustvo`:  uslovi radnog iskustva za zvanja i funkcije: različita radna mesta, ne isto pitanje.
_INTERNO = re.compile(r"\b(?:iz|u|po|na osnovu)\s+(?:st\.|stava|člana|čl\.|tačke|tač\.)\s*[\d.\s,i-]+(?:\.\s*)?"
                      r"(?:do\s+[\d.]+\s*)?ovog\s+(?:člana|zakona)", re.I)
_INSPEKTOR = re.compile(r"(\w+)\s+inspektor", re.I)
_NE_VRSTA_INSPEKTORA = {"na", "rešenje", "rešenja", "protiv", "koji", "da", "i", "je", "ili", "nadležni", "nadležnog",
                        "nadležnom"}
_ISKUSTVO = re.compile(r"radnog iskustva|radno iskustvo", re.I)


def vrste_inspektora(tekst: str) -> set[str]:
    return {m.group(1)[:6] for m in _INSPEKTOR.finditer(tekst.lower())
            if m.group(1) not in _NE_VRSTA_INSPEKTORA}


def razlog_odbacivanja(a: str, b: str) -> str | None:
    """Zašto par sa signalom NIJE kandidat (različita materija), ili None."""
    if _INTERNO.search(a) and _INTERNO.search(b):
        return "interno"
    ia, ib = vrste_inspektora(a), vrste_inspektora(b)
    if ia and ib and not (ia & ib):
        return "inspekcija"
    if _ISKUSTVO.search(a) and _ISKUSTVO.search(b):
        return "iskustvo"
    return None


# samo glagolski oblici; „dozvoljeni iznos“ i sl. nisu modalnost
_DOZVOLA = re.compile(r"\b(?:može|mogu|dužan je|dužni su|dužna je|ima pravo|imaju pravo)\b")
_ZABRANA = re.compile(r"\b(?:ne može|ne mogu|nije dužan|nisu dužni|nije dužna|nema pravo|nemaju pravo|zabranjeno je)\b")


def modalnost(tekst: str) -> set[str]:
    out = set()
    bez_zabrane = _ZABRANA.sub(" ", tekst)
    if _ZABRANA.search(tekst):
        out.add("zabrana")
    if _DOZVOLA.search(bez_zabrane):
        out.add("dozvola")
    return out


# --------------------------------------------------------------------------- pomoćno

def norm_hash(t: str) -> str:
    return hashlib.sha256(" ".join(t.split()).encode("utf-8")).hexdigest()[:16]


def oznaka_kandidata(a: str, b: str) -> str:
    x, y = sorted((a, b))
    return "H-" + hashlib.sha1(f"{x}|{y}".encode("utf-8")).hexdigest()[:8]


def razlika_reci(a: str, b: str, najvise: int = 14) -> tuple[str, str]:
    """Reči koje su samo u prvom, odnosno samo u drugom tekstu (najduži delovi)."""
    import difflib
    wa, wb = a.split(), b.split()
    sm = difflib.SequenceMatcher(a=[w.lower().strip(",.;:") for w in wa], b=[w.lower().strip(",.;:") for w in wb],
                                 autojunk=False)
    sa, sb = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op in ("delete", "replace"):
            sa.append(" ".join(wa[i1:i2]))
        if op in ("insert", "replace"):
            sb.append(" ".join(wb[j1:j2]))

    def skrati(delovi: list[str]) -> str:
        delovi = sorted(delovi, key=len, reverse=True)[:2]
        t = " … ".join(d.strip(" ,.;:") for d in delovi if d.strip(" ,.;:"))
        reci = t.split()
        return " ".join(reci[:najvise]) + (" …" if len(reci) > najvise else "")
    return skrati(sa), skrati(sb)


def kljuc_glasnika(broj: str) -> tuple[int, int]:
    n, god = broj.split("/")
    return int(god), int(n)


def fmt(v: float) -> str:
    s = f"{v:,.2f}".rstrip("0").rstrip(".")
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def naziv_oblasti(meta: dict) -> str | None:
    """Drugi nivo PIS klasifikacije bez rimskog broja: „V MONETARNI SISTEM, …“ → „Monetarni sistem, …“."""
    put = [o for o in (meta.get("oblast") or []) if o != "REPUBLIČKI PROPISI"]
    if not put:
        return None
    t = re.sub(r"^[IVXLC]+\s+", "", put[0].strip())
    return t[:1].upper() + t[1:].lower()


def oblast_akta(meta_path: Path) -> str:
    deo = meta_path.relative_to(ROOT / "propisi").parts
    return deo[1] if deo[0] == "zakoni" and len(deo) > 2 else deo[0]


# --------------------------------------------------------------------------- korpus

def odredbe_akta(clanovi: list[dict]) -> tuple[list[tuple[str, str]], int]:
    """(oznaka, tekst sa tačkama) stavova koji ulaze u pretragu, i broj izostavljenih stavova priloga."""
    out, prilog = [], 0
    osnovni = [c for c in clanovi if "samostalni_clan" not in c]
    for c in osnovni:
        svi = c.get("stavovi", [])
        if c is osnovni[-1] and (p := pocetak_priloga(svi)) is not None:
            prilog += len(svi) - p
            svi = svi[:p]
        for st in svi:
            tekst = " ".join(delovi_stava(st))
            if (len(tekst) < MIN_DUZINA or kazneni(c, tekst) or _PRELAZNO.search(c.get("glava") or "")
                    or _ZAVRSNO_STAV.search(tekst)):
                continue
            out.append((st["id"], tekst))
    return out, prilog


def ucitaj(ogranici: set[str] | None = None):
    akti, stavovi, izuzeto = {}, [], defaultdict(int)
    nazivi: dict[str, str] = {}
    prilog_stavova = 0  # „stavovi“ priloga spojenih sa poslednjim članom, van pretrage
    for meta_path in sorted((ROOT / "propisi").glob("**/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if ogranici and meta["id"] not in ogranici:
            continue
        razlog = razlog_izuzimanja(meta)
        if razlog:
            izuzeto[razlog] += 1
            continue
        n = naziv_oblasti(meta)
        if n and oblast_akta(meta_path) not in nazivi and meta["vrsta"] != "ustav":
            nazivi[oblast_akta(meta_path)] = n
        gl = meta.get("sluzbeni_glasnik") or []
        poslednji = max((g["broj"] for g in gl), key=kljuc_glasnika, default=None)
        datum = max((g.get("datum_objave") or "" for g in gl), default="")
        akti[meta["id"]] = {"id": meta["id"], "naziv": meta["naziv"], "vrsta": meta["vrsta"],
                            "oblast": oblast_akta(meta_path), "glasnik": poslednji, "datum": datum,
                            "verzija": meta["verzija"]["zakljucno_sa"]}
        cl = json.loads((meta_path.parent / "clanovi.json").read_text(encoding="utf-8"))
        odredbe, prilog = odredbe_akta(cl["clanovi"])
        prilog_stavova += prilog
        stavovi += [{"id": i, "akt": meta["id"], "tekst": t} for i, t in odredbe]
    return akti, stavovi, dict(izuzeto), nazivi, prilog_stavova


# Prilog spojen sa poslednjim članom (plan, tarifa, obrasci): ingest za zakone izdvaja u `prilozi` samo deo
# posle potpisa, pa je npr. ceo Prostorni plan RS „čl. 12 st. 2–7038“. Takvi „stavovi“ nisu odredbe i ne
# ulaze u pretragu kolizija (dok se ne izdvoje u ingestu): od prvog naslova priloga do kraja člana.
_PRILOG = re.compile(r"^(?:prilog|obrazac)\b|^(?:taksena )?tarifa\b", re.I)


def pocetak_priloga(stavovi: list[dict]) -> int | None:
    """Indeks stava poslednjeg člana gde počinje prilog (naslov „Prilog 1“, „TARIFA …“ ili ceo red velikim
    slovima, kao „PROSTORNI PLAN REPUBLIKE SRBIJE …“), ili None."""
    for i, st in enumerate(stavovi[1:], 1):
        t = st["tekst"].strip()
        if len(t) < 120 and (_PRILOG.match(t) or (t.isupper() and len(t) > 10)):
            return i
    return None


def _opsezi_akata(akt: list[str]):
    """Stavovi jednog akta su uzastopni: (početak, kraj) za svaki stav."""
    import numpy as np
    od = np.zeros(len(akt), np.int64)
    do = np.zeros(len(akt), np.int64)
    p = 0
    for i in range(1, len(akt) + 1):
        if i == len(akt) or akt[i] != akt[p]:
            od[p:i], do[p:i] = p, i
            p = i
    return od, do


def _top_parovi(slicnost_bloka, a: int, od, do, prag: float, k: int, parovi: dict) -> None:
    import numpy as np
    S = slicnost_bloka
    n = S.shape[1]
    for i in range(S.shape[0]):
        S[i, od[a + i]:do[a + i]] = 0.0  # isti akt se ne poredi sam sa sobom
    kk = min(k, n - 1)
    # Vrednosti se zaokružuju, a izbor k najsličnijih ne zavisi od redosleda jednakih vrednosti:
    # np.argpartition (SIMD sortiranje) bira različite elemente kod izjednačenja na različitim CPU-ima.
    # Determinizam među procesorima je zagarantovan za TF-IDF (float64, retke matrice). Kod --vektori
    # (float32, BLAS) proizvod može da se razlikuje u poslednjim bitovima, pa se zaokružuje grublje,
    # ali vrednost tačno na granici zaokruživanja i dalje može da ispadne različito.
    S = np.round(S.astype(np.float64), 9 if S.dtype == np.float64 else 5)
    kti = -np.partition(-S, kk - 1, axis=1)[:, kk - 1]
    for i in range(S.shape[0]):
        idx = np.flatnonzero(S[i] >= max(prag, float(kti[i])))
        if not len(idx):
            continue
        idx = idx[np.lexsort((idx, -S[i, idx]))][:kk]
        gi = a + i
        for gj in idx.tolist():
            parovi[(min(gi, gj), max(gi, gj))] = round(float(S[i, gj]), 4)


def susedi_tfidf(tekstovi: list[str], akt: list[str], prag: float, k: int):
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import normalize

    vec = TfidfVectorizer(lowercase=True, min_df=2, max_df=0.05, ngram_range=(1, 2), sublinear_tf=True,
                          token_pattern=r"(?u)\b\w\w+\b", dtype=np.float64)
    X = normalize(vec.fit_transform(tekstovi)).tocsr()
    XT = X.T.tocsc()
    od, do = _opsezi_akata(akt)
    parovi: dict[tuple[int, int], float] = {}
    for a in range(0, X.shape[0], 1000):
        _top_parovi((X[a:a + 1000] @ XT).toarray(), a, od, do, prag, k, parovi)
    return parovi


def susedi_vektori(putanja: Path, ids: list[str], akt: list[str], prag: float, k: int):
    """bge-m3 vektori (npz sa `ids` i `v` float32/int8, red po stavu)."""
    import numpy as np
    z = np.load(putanja, allow_pickle=False)
    poz = {s: i for i, s in enumerate(z["ids"].tolist())}
    V = z["v"].astype(np.float32)
    V /= np.linalg.norm(V, axis=1, keepdims=True) + 1e-9
    red = np.array([poz.get(s, -1) for s in ids])
    ima = red >= 0
    M = np.zeros((len(ids), V.shape[1]), np.float32)
    M[ima] = V[red[ima]]
    od, do = _opsezi_akata(akt)
    parovi: dict[tuple[int, int], float] = {}
    for a in range(0, len(ids), 1000):
        _top_parovi(M[a:a + 1000] @ M.T, a, od, do, prag, k, parovi)
    return parovi


# --------------------------------------------------------------------------- opis

def opis_vrednosti(razlike) -> str:
    delovi = []
    for _key, va, vb, fraza in razlike[:2]:
        f = lambda vs: " / ".join(fmt(v) for v in sorted(vs))  # noqa: E731
        if _key[0] == "trajanje":
            f = lambda vs: " / ".join(trajanje_tekst(v) for v in sorted(vs))  # noqa: E731
        delovi.append(f"različita vrednost ({fraza}): {f(va)} ↔ {f(vb)}")
    out = "; ".join(delovi)
    return out[:1].upper() + out[1:]


def trajanje_tekst(dana: float) -> str:
    """Trajanje u danima nazad u čitljiv oblik: 365,25 → „1 god.“, 91,3 → „3 mes.“, 60 → „60 dana“."""
    for jed, d in (("god.", DANA["godina"]), ("mes.", DANA["mesec"])):
        n = dana / d
        if n >= 1 and abs(n - round(n)) < 1e-6:
            return f"{fmt(round(n))} {jed}"
    return f"{fmt(dana)} dana"


def fraza_konteksta(tekst: str, jed: str, ctx: str) -> str:
    """„dana od dana prijema rešenja“: jedinica sa rečima posle nje, kako stoji u tekstu."""
    for j, r in _KOL:
        if osnovna_jedinica(j) != jed:
            continue
        for m in r.finditer(tekst):
            reci = [w for w in m.group(2).lower().split() if w not in _STOP][:3]
            if " ".join(_koren(w) for w in reci) == ctx:
                if jed == "trajanje":  # jedinica je uz vrednost („3 mes.“, „60 dana“)
                    return m.group(2).strip()
                jedinica = m.group(0)[len(m.group(1)):len(m.group(0)) - len(m.group(2))].strip(" )")
                return f"{jedinica} {m.group(2).strip()}"
    return jed


# --------------------------------------------------------------------------- glavni tok

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--vektori", type=Path, help="npz sa bge-m3 vektorima stavova (ids, v); bez njega TF-IDF")
    ap.add_argument("--prag", type=float, default=PRAG_SLICNOSTI)
    ap.add_argument("--suseda", type=int, default=SUSEDA)
    ap.add_argument("--akti", help="samo ovi akti (zarezom), za testove")
    ap.add_argument("--izlaz", type=Path, default=IZLAZ)
    a = ap.parse_args(argv)

    if a.akti and a.izlaz == IZLAZ:
        ap.error("--akti zahteva --izlaz (inače bi delimičan rezultat prepisao kolizije/kandidati-korpus.json)")
    akti, stavovi, izuzeto, nazivi, prilog_stavova = ucitaj(set(a.akti.split(",")) if a.akti else None)
    ids = [s["id"] for s in stavovi]
    akt = [s["akt"] for s in stavovi]
    low = [s["tekst"].lower() for s in stavovi]
    print(f"{len(akti)} akata, {len(stavovi)} stavova u pretrazi; izuzeto akata: {izuzeto}; "
          f"stavova priloga: {prilog_stavova}", file=sys.stderr)
    if a.vektori:
        parovi = susedi_vektori(a.vektori, ids, akt, a.prag, a.suseda)
        metoda = "bge-m3"
    else:
        parovi = susedi_tfidf(low, akt, a.prag, a.suseda)
        metoda = "tfidf"
    print(f"{len(parovi)} sličnih parova (≥ {a.prag})", file=sys.stderr)

    kol = {}
    mod = {}
    odbaceno: dict[str, int] = defaultdict(int)
    kandidati = []
    for (i, j), sl in sorted(parovi.items()):
        si, sj = stavovi[i], stavovi[j]
        if low[i] == low[j]:
            continue
        signali, razlike = [], []
        ki = kol.setdefault(i, kolicine(low[i]))
        kj = kol.setdefault(j, kolicine(low[j]))
        for key in sorted(set(ki) & set(kj)):
            if not iste_vrednosti(ki[key], kj[key], key[0]):
                razlike.append((key, ki[key], kj[key], fraza_konteksta(low[i], *key)))
        if razlike:
            signali.append("vrednost")
        mi = mod.setdefault(i, modalnost(low[i]))
        mj = mod.setdefault(j, modalnost(low[j]))
        if sl >= 0.7 and (("zabrana" in mi and "zabrana" not in mj and "dozvola" in mj)
                          or ("zabrana" in mj and "zabrana" not in mi and "dozvola" in mi)):
            signali.append("modalnost")
        if not signali:
            continue
        razlog = razlog_odbacivanja(low[i], low[j])
        if razlog:
            odbaceno[razlog] += 1
            continue

        ai, aj = akti[si["akt"]], akti[sj["akt"]]
        # viša / prva: Ustav ispred zakona; među zakonima po oznaci odredbe. Redosled ne sme da zavisi od
        # datuma izmene akta: izmena drugog člana zakona ne sme da zameni strane u paru.
        if aj["vrsta"] == "ustav" or (ai["vrsta"] != "ustav" and si["id"] > sj["id"]):
            si, sj, ai, aj = sj, si, aj, ai
            razlike = [(k, vb, va, f) for k, va, vb, f in razlike]
            i, j = j, i
        odnos = "vertikalni" if ai["vrsta"] == "ustav" else "horizontalni"
        delovi = []
        if "vrednost" in signali:
            delovi.append(opis_vrednosti(razlike))
        if "modalnost" in signali:
            zab, doz = (si, sj) if "zabrana" in mod[i] else (sj, si)
            delovi.append(f"Modalnost: {akti[doz['akt']]['naziv']} dopušta ili nalaže („može“, „dužan je“), "
                          f"a {akti[zab['akt']]['naziv']} isključuje („ne može“, „nije dužan“)")
        kandidati.append({
            "id": oznaka_kandidata(si["id"], sj["id"]),
            "odnos": odnos,
            "pravilo": "lex superior" if odnos == "vertikalni" else "lex specialis / lex posterior",
            "noviji": None if odnos == "vertikalni" or ai["datum"] == aj["datum"] else aj["id"],
            "oblast": ai["oblast"] if ai["vrsta"] != "ustav" else aj["oblast"],
            "oblasti": sorted({ai["oblast"], aj["oblast"]}),
            "signali": signali,
            "slicnost": sl,
            "opis": "; ".join(delovi),
            "prva": {"id": si["id"], "verzija": ai["verzija"], "tekst_hash": norm_hash(si["tekst"])},
            "druga": {"id": sj["id"], "verzija": aj["verzija"], "tekst_hash": norm_hash(sj["tekst"])},
        })

    kandidati.sort(key=lambda k: (k["oblast"], -k["slicnost"], k["id"]))
    po_oblasti: dict[str, int] = defaultdict(int)
    for k in kandidati:
        po_oblasti[k["oblast"]] += 1
    out = {
        "generisano_alatom": "alati/kandidati_korpus.py",
        "metoda": metoda,
        "prag_slicnosti": a.prag,
        "obuhvat": {"akata": len(akti), "stavova": len(stavovi), "izuzeto_akata": izuzeto,
                    "izuzeto_prilog_stavova": prilog_stavova,
                    "odbaceno_parova": dict(sorted(odbaceno.items()))},
        "po_oblasti": dict(sorted(po_oblasti.items())),
        "nazivi_oblasti": dict(sorted(nazivi.items())),
        "napomena": ("noviji = akt sa novijim brojem Sl. glasnika (po aktu, ne po odredbi: datum izmene pojedinačnog "
                     "stava u prečišćenom tekstu nije poznat)"),
        "kandidati": kandidati,
    }
    a.izlaz.write_text(json.dumps(out, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"{len(kandidati)} kandidata → {a.izlaz.relative_to(ROOT) if a.izlaz.is_relative_to(ROOT) else a.izlaz}",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
