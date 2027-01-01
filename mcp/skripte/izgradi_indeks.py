#!/usr/bin/env python3
"""Gradi indeks za MCP server iz kanonskog korpusa.

Ulaz (samo fajlovi iz repozitorijuma):
  propisi/**/meta.json, propisi/**/clanovi.json   kanonski korpus
  propisi/**/istorija.json                        raniji tekst izmenjenih članova (alati/prati_glasnik.py)
  registar/pis/popis.jsonl                        PIS veze (GUID → URL)
  kolizije/kandidati.json                         heuristički kandidati, izborni pilot (korak 1)
  kolizije/kandidati-korpus.json                  heuristički kandidati, ceo korpus (korak 1)
  kolizije/ocene-llm.json                         LLM ocene kandidata (korak 1b, ako postoje)
  kolizije/nalazi-lean.json                       nalazi iz Lean registra (korak 2)
  lean/**/*.lean                                  Lean reference na odredbe (statički)
  mcp/podaci/vazenje.json                         ručno uneti datumi koje tekst ne daje

Izlaz (mcp/build/, ne ide u git):
  korpus.sql       šema + podaci za D1 baza `serbianlaw-korpus`
  korpus.sqlite    ista baza lokalno (za merenje veličine i testove)
  stavovi.jsonl    tekst po stavu za embedding (ulaz za skripte/vektori.py)
  statistika.json  veličina baze, broj redova i vektora

Pokretanje (iz korena repozitorijuma ili iz mcp/):
  python3 mcp/skripte/izgradi_indeks.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path

MCP = Path(__file__).resolve().parent.parent
ROOT = MCP.parent
sys.path.insert(0, str(MCP / "skripte"))
sys.path.insert(0, str(ROOT / "alati"))

from normalizacija import normalizuj, u_latinicu  # noqa: E402
import bez_clanova  # noqa: E402
import ingest  # noqa: E402
import istorija  # noqa: E402
import izmene_clanova  # noqa: E402
from otisak import otisak_stavova  # noqa: E402
from izmene import KORPUS, OPSEG, Otisci, baze_akata, fts_red, naredbe_ins, otisak_seme  # noqa: E402
try:  # posle PR #9 parser je alati/ingest.py
    from ingest import anchor_id as sidro  # noqa: E402
except ImportError:
    from ingest_paragraf import anchor_id as sidro  # noqa: E402
from proveri_reference import extract_static_refs, norm_hash  # noqa: E402

BUILD = MCP / "build"
GITHUB = "https://github.com/srmarjan-mdcs/SerbianLaw-public/blob/main/"
EMBEDDING_DIM = 1024  # @cf/baai/bge-m3

# Položaj akta u hijerarhiji (samo za sortiranje i prikaz; pravi model je
# parcijalni poredak u lean/SerbianLaw/Osnove/Akt.lean).
POLOZAJ = {"ustav": 1, "ustavni_zakon": 2, "zakon": 3, "zakonik": 3, "uredba": 4, "pravilnik": 5, "odluka": 5}
# Rang za redosled iz položaja podzakonskog akta u hijerarhiji (meta.json → polozaj, konstruktor
# `Polozaj` iz lean/SerbianLaw/Osnove/Akt.lean); kad položaj nije poznat, rang po vrsti.
RANG_POLOZAJA = {"uredba": 4, "odlukaVlade": 4, "pravilnik": 5, "opstiAktRegulatora": 5}


# --------------------------------------------------------------------------- šema

SEMA = """
DROP TABLE IF EXISTS meta;
DROP TABLE IF EXISTS akti;
DROP TABLE IF EXISTS glasnici;
DROP TABLE IF EXISTS odredbe;
DROP TABLE IF EXISTS verzije;
DROP TABLE IF EXISTS odredbe_fts;
DROP TABLE IF EXISTS upucivanja;
DROP TABLE IF EXISTS pojmovi;
DROP TABLE IF EXISTS nalazi;
DROP TABLE IF EXISTS nalazi_odredbe;
DROP TABLE IF EXISTS lean_reference;
DROP TABLE IF EXISTS osnov_donosenja;
DROP TABLE IF EXISTS otisci_akata;

CREATE TABLE meta (kljuc TEXT PRIMARY KEY, vrednost TEXT);

CREATE TABLE akti (
  id TEXT PRIMARY KEY,
  naziv TEXT NOT NULL,
  naziv_norm TEXT NOT NULL,
  skraceno TEXT,
  vrsta TEXT NOT NULL,
  polozaj INTEGER NOT NULL,
  donosilac TEXT,
  oblast TEXT,
  status TEXT,
  verzija TEXT,
  vrsta_teksta TEXT,
  eli TEXT,
  pis_url TEXT,
  izvor_url TEXT,
  preuzeto TEXT,
  putanja TEXT
);

-- Istorija objavljivanja akta; datumi su ISO (YYYY-MM-DD), NULL = nepoznato.
CREATE TABLE glasnici (
  akt_id TEXT NOT NULL,
  redosled INTEGER NOT NULL,
  broj TEXT NOT NULL,
  opis TEXT,
  datum_objave TEXT,
  stupanje_na_snagu TEXT,
  stupanje_izvor TEXT,        -- odredba ili napomena iz koje je datum izveden
  primena_napomena TEXT,      -- odložena primena (tekst odredbe)
  primena_odredba TEXT,
  PRIMARY KEY (akt_id, redosled)
);

-- Član, stav i tačka; rb = početak opsega akta (iz heša id-ja, skripte/izmene.py) + redni broj u aktu,
-- pa izmena jednog akta ne menja redove ostalih. Redosled po rb ima smisla samo unutar akta.
CREATE TABLE odredbe (
  rb INTEGER PRIMARY KEY,
  id TEXT NOT NULL UNIQUE,
  akt_id TEXT NOT NULL,
  clan_id TEXT NOT NULL,
  nivo TEXT NOT NULL,          -- clan | stav | tacka
  clan TEXT NOT NULL,
  stav INTEGER,
  tacka INTEGER,
  samostalni_glasnik TEXT,     -- samostalni član zakona o izmenama
  naslov TEXT,
  glava TEXT,
  tekst TEXT NOT NULL,
  sidro TEXT,                  -- HTML sidro u tekst.md
  vektor_id TEXT
);
CREATE INDEX odredbe_clan ON odredbe(clan_id);
CREATE INDEX odredbe_akt ON odredbe(akt_id, rb);

-- Verzije teksta odredbe: važeći tekst i, za akte menjane od početka praćenja glasnika, raniji tekst
-- (i odredaba kojih više nema u aktu). vazi_od_tacno = 0 znači „najkasnije od“; vazi_do je prvi dan
-- kada tekst više ne važi. nema_od je dan od kog odredbe pouzdano nema u aktu (NULL: ostala je ili se ne zna).
CREATE TABLE verzije (
  odredba_id TEXT NOT NULL,
  verzija TEXT NOT NULL,
  vazi_od TEXT,
  vazi_od_tacno INTEGER NOT NULL DEFAULT 0,
  vazi_do TEXT,
  nema_od TEXT,
  tekst_hash TEXT NOT NULL,
  tekst TEXT,               -- NULL: isti kao odredbe.tekst (važeća verzija), da se tekst ne čuva dvaput
  PRIMARY KEY (odredba_id, verzija)
) WITHOUT ROWID;            -- jedan upisan red umesto dva (tabela i indeks)

-- Pretraga po stavu (tekst sa tačkama) i naslovu člana, nad normalizovanim tekstom.
CREATE VIRTUAL TABLE odredbe_fts USING fts5(
  tekst, naslov, content='', contentless_delete=1, tokenize='unicode61 remove_diacritics 2'
);

CREATE TABLE upucivanja (
  izvor_id TEXT NOT NULL,
  cilj_akt TEXT,
  cilj_clan TEXT,
  cilj_stav INTEGER,
  cilj_tacka INTEGER,
  cilj_id TEXT,              -- postoji u korpusu (inače NULL)
  izraz TEXT NOT NULL,       -- tačan izraz iz teksta
  nacin TEXT NOT NULL        -- izricito | pretpostavljeno | spoljni
);
CREATE INDEX upucivanja_izvor ON upucivanja(izvor_id);
CREATE INDEX upucivanja_cilj ON upucivanja(cilj_id);
CREATE INDEX upucivanja_cilj_clan ON upucivanja(cilj_akt, cilj_clan);

CREATE TABLE pojmovi (
  pojam TEXT NOT NULL,
  pojam_norm TEXT NOT NULL,
  odredba_id TEXT NOT NULL,
  definicija TEXT NOT NULL,
  vrsta TEXT NOT NULL        -- skracenica (u daljem tekstu) | definicija
);
CREATE INDEX pojmovi_norm ON pojmovi(pojam_norm);

CREATE TABLE nalazi (
  id TEXT PRIMARY KEY,
  izvor TEXT NOT NULL,       -- lean | llm | heuristika
  status TEXT NOT NULL,
  vrsta TEXT NOT NULL,       -- vertikalni | horizontalni | unutrasnji
  tema TEXT,
  oblast TEXT,               -- oblast korpusa (propisi/zakoni/<oblast>), za heurističke i LLM nalaze
  opis TEXT NOT NULL,
  dokaz TEXT,
  dokaz_url TEXT
);

CREATE TABLE nalazi_odredbe (
  nalaz_id TEXT NOT NULL,
  odredba_id TEXT NOT NULL,
  uloga TEXT NOT NULL,       -- visa | niza | prva | druga | odredba
  verzija TEXT,
  tekst_hash TEXT,
  tekst_hash_aktuelan INTEGER  -- 1 ako se heš poklapa sa tekstom u korpusu
);
CREATE INDEX nalazi_odredbe_odr ON nalazi_odredbe(odredba_id);
CREATE INDEX nalazi_odredbe_nalaz ON nalazi_odredbe(nalaz_id);

CREATE TABLE lean_reference (
  odredba_id TEXT NOT NULL,
  lokacija TEXT NOT NULL,
  url TEXT NOT NULL,
  verzija TEXT,
  tekst_hash TEXT,
  tekst_hash_aktuelan INTEGER
);
CREATE INDEX lean_reference_odr ON lean_reference(odredba_id);

-- Podzakonski akt → viši akt na osnovu kog je donet (meta.json → osnov_donosenja; lex superior).
CREATE TABLE osnov_donosenja (
  akt_id TEXT NOT NULL,      -- podzakonski akt
  osnov_akt TEXT,            -- akt u korpusu (NULL: van korpusa, tada je naziv)
  naziv TEXT,
  clanovi TEXT,              -- članovi osnova iz uvoda akta, razdvojeni zarezom
  izvor TEXT NOT NULL        -- pis | uvod | pis,uvod
);
CREATE INDEX osnov_donosenja_akt ON osnov_donosenja(akt_id);
CREATE INDEX osnov_donosenja_osnov ON osnov_donosenja(osnov_akt);

-- Otisak redova svakog akta po tabeli: sledeća objava upisuje samo akte čiji se otisak razlikuje (skripte/izmene.py).
CREATE TABLE otisci_akata (
  akt_id TEXT PRIMARY KEY,
  baza INTEGER NOT NULL,     -- početak opsega za odredbe.rb
  otisci TEXT NOT NULL       -- JSON: tabela → otisak
) WITHOUT ROWID;
"""

# --------------------------------------------------------------------------- pomoćno


def iso_plus(datum: str | None, dana: int) -> str | None:
    if not datum:
        return None
    return (dt.date.fromisoformat(datum) + dt.timedelta(days=dana)).isoformat()


STUPANJE_RE = re.compile(
    r"(?:Ovaj|ovaj) (?:zakon|ustav) stupa na snagu (narednog|osmog|danom|[a-zčćšžđ]+og) ?(?:dana)?"
)
REDNI_DAN = {"narednog": 1, "osmog": 8, "danom": 0, "petnaestog": 15, "tridesetog": 30}


def stupanje_iz_teksta(tekst: str, datum_objave: str | None) -> tuple[str | None, str | None]:
    """Vraća (datum, objašnjenje) iz odredbe o stupanju na snagu."""
    m = STUPANJE_RE.search(tekst)
    if not m:
        return None, None
    rec = m.group(1)
    if rec == "danom" and "proglašenja" in tekst:
        return None, "danom proglašenja (datum proglašenja nije u korpusu)"
    if rec not in REDNI_DAN:
        return None, f"nepoznat izraz: {rec}"
    if not datum_objave:
        return None, f"{rec} dana od objavljivanja (datum objave nije u korpusu)"
    return iso_plus(datum_objave, REDNI_DAN[rec]), f"{rec} dana od objavljivanja ({datum_objave})"


def tekst_stava(st: dict) -> str:
    return "\n".join(ingest.delovi_stava(st))


def oznaka_stava(st: dict, redni: int) -> int | str:
    """Broj stava kao u aktu: broj, a tekst samo za stav sa slovom („21a“)."""
    b = ingest.broj_stava(st, redni)
    return int(b) if b.isdigit() else b


def vektor_id(odredba_id: str) -> str:
    # Vectorize: id najviše 64 bajta.
    if len(odredba_id.encode()) <= 64:
        return odredba_id
    return "h:" + hashlib.sha256(odredba_id.encode()).hexdigest()[:40]


# --------------------------------------------------------------------------- upućivanja

_BROJ = r"\d+[a-zа-ш]?"
_LISTA = rf"{_BROJ}\.?(?:\s*(?:,|i|ili|do|-|–)\s*{_BROJ}\.?)*"
UPUC_RE = re.compile(
    rf"\b(?P<rec>čl\.|član(?:a|u|om|ova|ovima)?)\s+(?P<clanovi>{_LISTA})"
    rf"(?:\s*(?:stav(?:a|u|om|ova)?|st\.)\s+(?P<stavovi>{_LISTA}))?"
    rf"(?:\s*(?:tačk(?:a|e|i|u|om)|tač\.)\s+(?P<tacke>{_LISTA})\)?)?"
)
POSLE_RE = re.compile(
    r"^\s*(?:(?P<ovaj>ovog (?:zakona|ustava))|(?P<ustav>Ustava\b)|"
    r"(?P<spoljni>(?:Zakona|zakona|Uredbe|uredbe|Pravilnika) [^,.;]{3,80}))"
)


def rasiri(lista: str | None) -> list[str]:
    if not lista:
        return []
    out: list[str] = []
    delovi = re.split(r"\s*(?:,|\bi\b|\bili\b)\s*", lista.replace(".", " ").strip())
    for d in delovi:
        d = d.strip()
        if not d:
            continue
        m = re.match(rf"^({_BROJ})\s*(?:-|–|do)\s*({_BROJ})$", d)
        if m and m.group(1).isdigit() and m.group(2).isdigit():
            a, b = int(m.group(1)), int(m.group(2))
            if 0 < b - a <= 50:
                out.extend(str(x) for x in range(a, b + 1))
                continue
        out.extend(x for x in re.findall(_BROJ, d))
    return out


def nadji_akt_po_nazivu(fraza: str, akti_norm: dict[str, str]) -> str | None:
    f = normalizuj(fraza)
    for akt_id, naziv in akti_norm.items():
        # „Zakona o lokalnim izborima“ ↔ „zakon o lokalnim izborima“
        osnova = naziv.split(" ", 1)[1] if " " in naziv else naziv
        if osnova and osnova in f:
            return akt_id
    return None


STAV_OVOG_CLANA_RE = re.compile(
    rf"\b(?:stav(?:a|u|om|ova)?|st\.)\s+(?P<stavovi>{_LISTA})"
    rf"(?:\s*(?:tačk(?:a|e|i|u|om)|tač\.)\s+(?P<tacke>{_LISTA})\)?)?\s*ovog člana"
)


# akti bez članova: „iz tačke 1. ove odluke“, „u tački 2. stav 1. ovog uputstva“, „iz stava 1. ove tačke“
TACKA_OVOG_AKTA_RE = re.compile(
    rf"\btačk(?:a|e|i|u|om|ama)\s+(?P<tacke>{_LISTA})(?:\s*(?:stav(?:a|u|om|ova)?|st\.)\s+(?P<stavovi>{_LISTA}))?"
    r"\s*ov(?:e|og)\s+(?:odluke|naredbe|uputstva|rešenja|zaključka|strategije|programa|plana|preporuke|obaveštenja)\b"
)
STAV_OVE_TACKE_RE = re.compile(rf"\bstav(?:a|u|om|ova)?\s+(?P<stavovi>{_LISTA})\s*ove tačke")


def upucivanja_na_tacke(izvor_id: str, akt_id: str, tekst: str, jedinica: str) -> list[dict]:
    osnova = izvor_id.split("/st-")[0].split("/", 1)[1]
    ciljevi = []
    if jedinica == "tacka":
        odeljak = osnova.removeprefix("tac-").rpartition("-")[0]
        for m in TACKA_OVOG_AKTA_RE.finditer(tekst):
            for t in rasiri(m.group("tacke")):
                for s in rasiri(m.group("stavovi")) or [None]:
                    ciljevi.append((f"{odeljak}-{t}" if odeljak else t, s, m.group(0)))
        for m in STAV_OVE_TACKE_RE.finditer(tekst):
            ciljevi += [(osnova.removeprefix("tac-"), s, m.group(0)) for s in rasiri(m.group("stavovi"))]
    return [{"izvor_id": izvor_id, "cilj_akt": akt_id, "cilj_clan": f"tac-{t}", "cilj_stav": int(s) if s else None,
             "cilj_tacka": None, "izraz": izraz.strip(), "nacin": "izricito", "_clan_prefiks": None}
            for t, s, izraz in ciljevi if not s or s.isdigit()]


def izvuci_upucivanja(izvor_id: str, akt_id: str, tekst: str, akti_norm: dict[str, str]) -> list[dict]:
    """Upućivanja iz teksta odredbe. U samostalnom članu zakona o izmenama
    „član N“ i „ovog zakona“ označavaju taj zakon o izmenama, ne osnovni zakon."""
    out = []
    clan_izvora = izvor_id.split("/st-")[0]
    izmena = re.match(r"^(?P<akt>[^/]+)/(?P<izm>izm-\d+-\d+)/", izvor_id)
    if jedinica := bez_clanova.jedinica_iz_id(izvor_id):
        out += upucivanja_na_tacke(izvor_id, akt_id, tekst, jedinica)
    for m in STAV_OVOG_CLANA_RE.finditer(tekst) if not jedinica else ():
        stavovi = [int(x) for x in rasiri(m.group("stavovi")) if x.isdigit()]
        tacke = [int(x) for x in rasiri(m.group("tacke")) if x.isdigit()]
        for st in stavovi:
            for t in (tacke or [None]):
                out.append({"izvor_id": izvor_id, "cilj_akt": akt_id, "cilj_clan": clan_izvora.rsplit("/cl-", 1)[1],
                            "cilj_stav": st, "cilj_tacka": t, "izraz": m.group(0).strip(), "nacin": "izricito",
                            "_clan_prefiks": clan_izvora.rsplit("/cl-", 1)[0]})
    for m in UPUC_RE.finditer(tekst):
        posle = tekst[m.end(): m.end() + 120]
        pm = POSLE_RE.match(posle)
        cilj_akt, nacin = akt_id, "pretpostavljeno"
        izraz = m.group(0).strip()
        if pm:
            if pm.group("ovaj"):
                nacin = "izricito"
                izraz += " " + pm.group("ovaj")
            elif pm.group("ustav"):
                cilj_akt, nacin = "ustav-rs", "izricito"
                izraz += " Ustava"
            else:
                fraza = pm.group("spoljni")
                izraz += " " + fraza
                cilj_akt = nadji_akt_po_nazivu(fraza, akti_norm)
                nacin = "izricito" if cilj_akt else "spoljni"
        if jedinica and cilj_akt == akt_id:
            continue  # akt nema članove: „član 5“ bez naziva akta je član nekog drugog propisa
        clanovi = rasiri(m.group("clanovi"))
        stavovi = [int(s) for s in rasiri(m.group("stavovi")) if s.isdigit()]
        tacke = [int(t) for t in rasiri(m.group("tacke")) if t.isdigit()]
        prefiks = None
        if izmena and cilj_akt == akt_id:
            # samostalni član: upućuje na članove zakona o izmenama
            prefiks = f"{izmena.group('akt')}/{izmena.group('izm')}"
        for c in clanovi:
            for s in (stavovi or [None]):
                for t in (tacke or [None]):
                    out.append({
                        "izvor_id": izvor_id, "cilj_akt": cilj_akt, "cilj_clan": c,
                        "cilj_stav": s, "cilj_tacka": t, "izraz": izraz, "nacin": nacin,
                        "_clan_prefiks": prefiks,
                    })
    return out


# --------------------------------------------------------------------------- pojmovnik

U_DALJEM_RE = re.compile(r"\(u daljem tekstu:\s*([^)]+)\)")
DEFINICIJA_RE = re.compile(r"^\s*\d+[.)]\s*(?P<pojam>[^,;:]{2,80}?)\s+(?:jeste|je|su|jesu|označava|označavaju|podrazumeva)\s+(?P<def>.+)$")
NASLOV_POJMOVI_RE = re.compile(r"(značenje|pojmov|izraz)", re.I)


def izvuci_pojmove(st: dict, clan: dict) -> list[dict]:
    out = []
    tekst = tekst_stava(st)
    for m in U_DALJEM_RE.finditer(tekst):
        for pojam in re.split(r"\s*(?:,|\bodnosno\b|\bi\b)\s*", m.group(1)):
            pojam = pojam.strip().strip("„“\"")
            if 1 < len(pojam) <= 80:
                # definicija: rečenica u kojoj je skraćenica uvedena
                pocetak = tekst.rfind(".", 0, m.start()) + 1
                kraj = tekst.find(".", m.end())
                recenica = tekst[pocetak: kraj + 1 if kraj >= 0 else None].strip()
                out.append({"pojam": pojam, "definicija": recenica, "vrsta": "skracenica", "odredba_id": st["id"]})
    if clan.get("naslov") and NASLOV_POJMOVI_RE.search(clan["naslov"]):
        for t in st["tacke"]:
            m = DEFINICIJA_RE.match(t["tekst"])
            if m:
                out.append({"pojam": m.group("pojam").strip(), "definicija": t["tekst"].strip(),
                            "vrsta": "definicija", "odredba_id": t["id"]})
    return out


# --------------------------------------------------------------------------- glavno


def ucitaj_pis() -> dict[tuple[str, str], str]:
    pis = {}
    putanja = ROOT / "registar" / "pis" / "popis.jsonl"
    if not putanja.exists():
        return pis
    for linija in putanja.open(encoding="utf-8"):
        d = json.loads(linija)
        pis.setdefault((normalizuj(d["vrsta"]), normalizuj(d["naziv"])), d["href"])
    return pis


GLASNIK_RE = re.compile(r"\b(\d{1,3}/\d{4})(?:-\d+)?")


def ucitaj_pis_verzije() -> dict[str, dict[str, str]]:
    """Registar PIS (registar/akti.jsonl): od kog dana se primenjuje svaka verzija
    prečišćenog teksta, po glasniku kojim se ta verzija završava.

    Ključ je ELI akta (ili normalizovan latinični naziv). Za verziju iz
    `prethodne_verzije` glasnik je poslednji broj u njenom nazivu
    („…: 104/2009-57, 99/2011-3“ → 99/2011); tekuća verzija (pis_id iz
    `izvori.pis.id`) se završava poslednjim glasnikom akta. Ostale verzije
    se preskaču.
    """
    out: dict[str, dict[str, str]] = {}
    putanja = ROOT / "registar" / "akti.jsonl"
    if not putanja.exists():
        return out
    with putanja.open(encoding="utf-8") as f:
        redovi = [json.loads(linija) for linija in f if linija.strip()]
    for d in redovi:
        prethodne = {str(p.get("pis_id")): p.get("naziv") or "" for p in d.get("prethodne_verzije") or []}
        tekuci = str(((d.get("izvori") or {}).get("pis") or {}).get("id") or "")
        po_glasniku: dict[str, str] = {}
        for v in d.get("verzije") or []:
            pid = str(v.get("pis_id"))
            if not v.get("primena_od"):
                continue
            if pid in prethodne:
                brojevi = GLASNIK_RE.findall(prethodne[pid].split(":")[-1])
                glasnik = brojevi[-1] if brojevi else None
            elif pid == tekuci:
                glasnik = (d.get("glasnik") or [{}])[-1].get("broj")
            else:
                glasnik = None  # verzija koja nije ni tekuća ni među prethodnim: ne nagađamo
            if glasnik:
                po_glasniku[glasnik] = v["primena_od"]
        if po_glasniku:
            for kljuc in (d.get("eli"), normalizuj(d.get("naziv_lat") or d.get("naziv") or "")):
                if kljuc:
                    out.setdefault(kljuc, po_glasniku)
    return out


def vazece_po_oznakama(akt_id: str, verzija: str, clanovi: dict, glasnici: list[dict], oznake: dict,
                       objave: dict[str, str] | None = None) -> dict[str, dict]:
    """id člana → {"vazi_od", "tacno": 0}: od kada najkasnije važi današnji tekst člana, po PIS oznakama o
    izmenama (alati/izmene_clanova.py). Izmena bez poznatog datuma dobija datum prve kasnije koja ga ima.
    `objave`: broj glasnika → datum objave, za izmene koje PIS ne navodi među izmenama akta (važe osmog dana)."""
    z = oznake.get(akt_id)
    if not z or z["verzija"] != verzija:
        return {}
    datumi: dict[str, str] = {}
    brojevi, sledeci = [], None
    for g in reversed([g for g in glasnici if g["akt_id"] == akt_id]):
        sledeci = g["stupanje_na_snagu"] or sledeci
        if sledeci:
            datumi[g["broj"]] = sledeci
        brojevi.insert(0, g["broj"])
    out = {}
    for c in clanovi["clanovi"]:
        if "samostalni_clan" in c or "jedinica" in c:
            continue
        moguce = izmene_clanova.moguce_izmene(z, c["broj"], brojevi)
        if all(b in datumi for b in moguce):
            # ranije objavljena izmena može da stupi na snagu kasnije, pa odlučuje datum, a ne redosled
            od = max(datumi[b] for b in moguce)
            if kasnija := z.get("kasnije", {}).get(c["broj"]):
                objava = (objave or {}).get(kasnija)
                if not objava:
                    continue  # od kada važi poslednja promena člana ne znamo
                od = max(od, (dt.date.fromisoformat(objava) + dt.timedelta(days=8)).isoformat())
            out[c["id"]] = {"vazi_od": od, "tacno": 0}
    return out


def ref_u_id(r: dict) -> str:
    if r.get("samostalniGlasnik"):
        broj, god = r["samostalniGlasnik"].split("/")
        osnova = f"{r['akt']}/izm-{broj}-{god}/cl-{r['clan']}"
    else:
        # „tac-3“, „odl-II“, „tekst“: osnovna jedinica akta bez članova već nosi svoj prefiks
        osnova = f"{r['akt']}/{r['clan']}" if bez_clanova.jedinica_iz_id(f"/{r['clan']}") else f"{r['akt']}/cl-{r['clan']}"
    if r.get("stav"):
        osnova += f"/st-{r['stav']}"
        if r.get("tacka"):
            osnova += f"/t-{r['tacka']}"
    return osnova


# ulazi indeksa i sajta: isto izdanje znači iste git stabla ovih putanja (ne samo isti tekst stavova)
ULAZI = ("propisi", "registar", "kolizije", "lean", "mcp/podaci", "mcp/skripte/izgradi_indeks.py", "alati/ingest.py",
         "alati/bez_clanova.py")


def otisak_ulaza() -> str | None:
    """SHA-256 nad git objektima ulaza (HEAD:<putanja>); sa sufiksom „+izmene“ ako radni
    direktorijum ima neusnimljene izmene u njima (takav build se ne objavljuje)."""
    try:
        objekti = subprocess.run(["git", "rev-parse", *(f"HEAD:{u}" for u in ULAZI)], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout.split()
        izmene = subprocess.run(["git", "status", "--porcelain", "--", *ULAZI], cwd=ROOT,
                                capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    h = hashlib.sha256("\n".join(objekti).encode()).hexdigest()
    return h + ("+izmene" if izmene else "")


def git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def lean_recenica(p: dict, vertikalni: bool) -> str:
    """Šta je u Lean-u dokazano za par (kolizije/lean-brojcani.json, kolizije/lean-nadleznosti.json), jednom rečenicom."""
    if "organi" in p["prva"]:
        return "Lean: dokazano je da nijedan navedeni organ nije ovlašćen po obe odredbe."
    g = p.get("granice")
    if not g:
        return f"Lean: razlika u vrednostima ({p['kontekst']}) je dokazana."
    sme, ne_sme = ("viša", "niža") if vertikalni else ("prva", "druga")
    if g["primer"]["dopusta"] == "druga":
        sme, ne_sme = ne_sme, sme
    uslov = f" ({g['uslov']})" if g.get("uslov") else ""
    return f"Lean: dokazano je da {g['primer']['tekst']}{uslov} dopušta {sme} odredba, a {ne_sme} ne."


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--bez-medjunarodnih", action="store_true",
                    help="izostavi akte iz oblasti MEĐUNARODNI UGOVORI (npr. kad baza mora da stane u 500 MB)")
    args = ap.parse_args()
    BUILD.mkdir(exist_ok=True)
    vazenje_rucno = json.loads((MCP / "podaci" / "vazenje.json").read_text(encoding="utf-8"))
    pis = ucitaj_pis()
    pis_verzije = ucitaj_pis_verzije()

    akti: list[dict] = []
    glasnici: list[dict] = []
    oznake_izmena = izmene_clanova.ucitaj()
    osnov: list[dict] = []
    odredbe: list[dict] = []
    verzije: list[dict] = []
    fts: list[tuple[int, str, str]] = []
    pojmovi: list[dict] = []
    stavovi_emb: list[dict] = []
    tekst_po_id: dict[str, str] = {}
    sirove_upuc: list[tuple[str, str, str]] = []

    meta_fajlovi = sorted((ROOT / "propisi").glob("**/meta.json"))
    metas = [json.loads(p.read_text(encoding="utf-8")) for p in meta_fajlovi]
    if args.bez_medjunarodnih:
        par = [(p, m) for p, m in zip(meta_fajlovi, metas) if (m.get("oblast") or [""])[0] != "MEĐUNARODNI UGOVORI"]
        print(f"izostavljeno međunarodnih ugovora: {len(metas) - len(par)}", file=sys.stderr)
        meta_fajlovi, metas = [p for p, _ in par], [m for _, m in par]
    objave = {g["broj"]: g["datum_objave"] for m in metas for g in m["sluzbeni_glasnik"] if g.get("datum_objave")}
    akti_norm = {m["id"]: normalizuj(m["naziv"]) for m in metas}

    baze = baze_akata(akti_norm)
    for meta_path, meta in zip(meta_fajlovi, metas):
        akt_id = meta["id"]
        rb = baze[akt_id] - 1  # prvi red akta dobija tačno početak opsega
        clanovi = json.loads((meta_path.parent / "clanovi.json").read_text(encoding="utf-8"))
        vrsta = meta["vrsta"]
        pis_url = pis.get((normalizuj(vrsta), normalizuj(meta["naziv"])))
        akti.append({
            "id": akt_id, "naziv": meta["naziv"], "naziv_norm": normalizuj(meta["naziv"]),
            "skraceno": meta.get("skraceno"), "vrsta": vrsta,
            "polozaj": RANG_POLOZAJA.get(meta.get("polozaj")) or POLOZAJ.get(vrsta, 9),
            "donosilac": meta.get("donosilac"), "oblast": ", ".join(meta.get("oblast", [])),
            "status": meta.get("status"), "verzija": meta["verzija"]["zakljucno_sa"],
            "vrsta_teksta": meta["verzija"].get("vrsta_teksta"), "eli": meta.get("eli") or meta["izvor"].get("eli"),
            "pis_url": pis_url, "izvor_url": meta["izvor"]["url"], "preuzeto": meta["izvor"]["preuzeto"],
            "putanja": meta_path.parent.relative_to(ROOT).as_posix(),
        })

        for o in meta.get("osnov_donosenja") or []:
            osnov.append({"akt_id": akt_id, "osnov_akt": o["akt"], "naziv": o.get("naziv"),
                          "clanovi": ", ".join(o["clanovi"]) or None, "izvor": ",".join(o["izvor"])})

        # --- glasnici i stupanje na snagu
        osnovni = [c for c in clanovi["clanovi"] if "samostalni_clan" not in c]
        samostalni = [c for c in clanovi["clanovi"] if "samostalni_clan" in c]
        rucno = vazenje_rucno.get("akti", {}).get(akt_id, {})
        eli_akta = meta.get("eli") or meta["izvor"].get("eli")
        pis_od = pis_verzije.get(eli_akta) or pis_verzije.get(normalizuj(meta["naziv"])) or {}
        for i, g in enumerate(meta["sluzbeni_glasnik"]):
            kandidati = osnovni if i == 0 else [c for c in samostalni
                                                if g["broj"] in c["samostalni_clan"].get("sluzbeni_glasnik", [])]
            r = rucno.get(g["broj"], {})
            datum_objave = g.get("datum_objave") or r.get("datum_objave")
            stupanje = izvor = primena = primena_odr = None
            for c in kandidati:
                for st in c["stavovi"]:
                    if STUPANJE_RE.search(st["tekst"]):
                        stupanje, objasnjenje = stupanje_iz_teksta(st["tekst"], datum_objave)
                        izvor = f"{st['id']}: {objasnjenje}"
                        if "primenjuj" in st["tekst"] or "počinje da se primenjuje" in st["tekst"]:
                            primena, primena_odr = st["tekst"], st["id"]
            if r.get("stupanje_na_snagu"):
                stupanje, izvor = r["stupanje_na_snagu"], r["izvor"]
            elif "izvor" in r and not stupanje:
                izvor = r["izvor"]  # npr. objava koja sama ne stupa na snagu
            pis_datum = pis_od.get(g["broj"])
            if pis_datum and not stupanje and "izvor" not in r:
                # Tekst ne daje datum (nema datuma objave ili je „danom proglašenja“):
                # PIS beleži od kog dana se primenjuje verzija teksta sa ovom izmenom.
                stupanje = pis_datum
                izvor = (f"PIS: prečišćeni tekst zaključno sa {g['broj']} primenjuje se od {pis_datum}"
                         + (f"; {izvor}" if izvor else ""))
            elif pis_datum and stupanje and pis_datum != stupanje:
                izvor = f"{izvor}; PIS beleži primenu tog teksta od {pis_datum}"
            glasnici.append({
                "akt_id": akt_id, "redosled": i, "broj": g["broj"], "opis": g.get("opis"),
                "datum_objave": datum_objave,
                "stupanje_na_snagu": stupanje, "stupanje_izvor": izvor,
                "primena_napomena": primena, "primena_odredba": primena_odr,
            })
        poslednji = glasnici[-1]
        verzija = meta["verzija"]["zakljucno_sa"]
        vazi_od = poslednji["stupanje_na_snagu"] if poslednji["broj"] == verzija else None

        # --- raniji tekst izmenjenih članova
        ist = istorija.ucitaj(meta_path.parent)
        vazece: dict[str, dict] = vazece_po_oznakama(akt_id, verzija, clanovi, glasnici, oznake_izmena, objave)
        if ist:
            ranije, po_istoriji = istorija.verzije_odredaba(ist, clanovi)
            promenjeni = {c["id"] for c in ist["clanovi"]}  # za njih je istorija tačnija od oznaka
            vazece = po_istoriji | {i: v for i, v in vazece.items() if i not in promenjeni}
            for oid, redovi in ranije.items():
                for r in redovi:
                    verzije.append({"odredba_id": oid, "verzija": r["verzija"], "vazi_od": r["vazi_od"],
                                    "vazi_od_tacno": r["tacno"], "vazi_do": r["vazi_do"], "nema_od": r["nema_od"],
                                    "tekst_hash": norm_hash(r["tekst"]), "tekst": r["tekst"]})

        # --- odredbe
        for c in clanovi["clanovi"]:
            od_clana = vazece.get(c["id"], {"vazi_od": vazi_od, "tacno": 0})
            sam_gl = c["samostalni_clan"]["sluzbeni_glasnik"][0] if "samostalni_clan" in c else None
            naslov = c.get("naslov") or (c["samostalni_clan"]["naslov"] if sam_gl else None)
            clan_tekst = "\n".join(tekst_stava(st) for st in c["stavovi"])
            rb += 1
            odredbe.append({"rb": rb, "id": c["id"], "akt_id": akt_id, "clan_id": c["id"], "nivo": "clan",
                            "clan": c["broj"], "stav": None, "tacka": None, "samostalni_glasnik": sam_gl,
                            "naslov": naslov, "glava": c.get("glava"), "tekst": clan_tekst, "sidro": sidro(c, oznaka_stava(c["stavovi"][0], 1) if c["stavovi"] else 1), "vektor_id": None})
            tekst_po_id[c["id"]] = clan_tekst
            for redni, st in enumerate(c["stavovi"], 1):
                si = oznaka_stava(st, redni)
                rb += 1
                tekst = tekst_stava(st)
                vid = vektor_id(st["id"])
                odredbe.append({"rb": rb, "id": st["id"], "akt_id": akt_id, "clan_id": c["id"], "nivo": "stav",
                                "clan": c["broj"], "stav": si, "tacka": None, "samostalni_glasnik": sam_gl,
                                "naslov": naslov, "glava": c.get("glava"), "tekst": tekst, "sidro": sidro(c, si), "vektor_id": vid})
                tekst_po_id[st["id"]] = tekst
                fts.append(fts_red(rb, tekst, naslov, sam_gl))
                verzije.append({"odredba_id": st["id"], "verzija": verzija, "vazi_od": od_clana["vazi_od"],
                                "vazi_od_tacno": od_clana["tacno"], "vazi_do": None, "nema_od": None, "tekst_hash": norm_hash(tekst), "tekst": None})
                pojmovi.extend(izvuci_pojmove(st, c))
                sirove_upuc.append((st["id"], akt_id, st["tekst"]))
                naziv_akta = meta["naziv"]
                oznaka = bez_clanova.naziv_jedinice(c) if "jedinica" in c else f"član {c['broj']}"
                oznaka += (f" ({naslov})" if naslov and not sam_gl else "")
                if sam_gl:
                    oznaka = f"samostalni član {c['broj']} izmena {sam_gl}"
                stavovi_emb.append({"id": vid, "odredba_id": st["id"], "akt": akt_id, "clan": c["broj"],
                                    "tekst": f"{naziv_akta}, {oznaka}, stav {si}: {tekst}"})
                for ti, t in enumerate(st["tacke"], 1):
                    rb += 1
                    odredbe.append({"rb": rb, "id": t["id"], "akt_id": akt_id, "clan_id": c["id"], "nivo": "tacka",
                                    "clan": c["broj"], "stav": si, "tacka": ti, "samostalni_glasnik": sam_gl,
                                    "naslov": naslov, "glava": c.get("glava"), "tekst": t["tekst"], "sidro": sidro(c, si), "vektor_id": None})
                    tekst_po_id[t["id"]] = t["tekst"]
                    verzije.append({"odredba_id": t["id"], "verzija": verzija, "vazi_od": od_clana["vazi_od"],
                                    "vazi_od_tacno": od_clana["tacno"], "vazi_do": None, "nema_od": None, "tekst_hash": norm_hash(t["tekst"]),
                                    "tekst": None})
                    sirove_upuc.append((t["id"], akt_id, t["tekst"]))
        if rb >= baze[akt_id] + OPSEG:
            raise SystemExit(f"{akt_id}: više od {OPSEG} odredaba, opseg rednih brojeva (izmene.OPSEG) je mali")

    ids = set(tekst_po_id)
    for p in pojmovi:
        p["pojam_norm"] = normalizuj(p["pojam"])

    # --- upućivanja
    upucivanja = []
    for izvor_id, akt_id, tekst in sirove_upuc:
        for u in izvuci_upucivanja(izvor_id, akt_id, tekst, akti_norm):
            cid = None
            prefiks = u.pop("_clan_prefiks", None)
            if u["cilj_akt"]:
                oznaka_cilja = u["cilj_clan"] if bez_clanova.jedinica_iz_id(f"/{u['cilj_clan']}") else f"cl-{u['cilj_clan']}"
                kand = f"{prefiks or u['cilj_akt']}/{oznaka_cilja}"
                if u["cilj_stav"]:
                    kand += f"/st-{u['cilj_stav']}"
                    if u["cilj_tacka"]:
                        kand += f"/t-{u['cilj_tacka']}"
                cid = kand if kand in ids else None
            u["cilj_id"] = cid
            upucivanja.append(u)

    # --- Lean reference (statički, bez potrebe za instaliranim Lean-om)
    lean_ref = []
    for r in extract_static_refs():
        oid = ref_u_id(r)
        if oid not in ids:
            continue
        fajl, linija = r["ime"].rsplit(":", 1)
        lean_ref.append({
            "odredba_id": oid, "lokacija": r["ime"], "url": f"{GITHUB}{fajl}#L{linija}",
            "verzija": r["verzija"], "tekst_hash": r.get("tekstHash"),
            "tekst_hash_aktuelan": None if not r.get("tekstHash") else int(norm_hash(tekst_po_id[oid]) == r["tekstHash"]),
        })

    # --- nalazi: Lean registar + heuristički kandidati
    nalazi, nalazi_odr = [], []
    lean_nalazi = json.loads((ROOT / "kolizije" / "nalazi-lean.json").read_text(encoding="utf-8"))["nalazi"]
    for n in lean_nalazi:
        p = n["predmet"]
        nalazi.append({"id": n["id"], "izvor": "lean", "status": n["status"], "vrsta": p["vrsta"], "tema": None,
                       "oblast": None,
                       "opis": n["opis"], "dokaz": n["dokaz"],
                       "dokaz_url": f"{GITHUB}lean/SerbianLaw/Kolizije/Pilot.lean"})
        uloge = ([("visa", p["visa"]), ("niza", p["niza"])] if p["vrsta"] == "vertikalni" else
                 [("prva", p["prva"]), ("druga", p["druga"])] if p["vrsta"] == "horizontalni" else
                 [("odredba", r) for r in p["odredbe"]])
        for uloga, r in uloge:
            oid = ref_u_id(r)
            aktuelan = None
            if r.get("tekstHash") and oid in tekst_po_id:
                aktuelan = int(norm_hash(tekst_po_id[oid]) == r["tekstHash"])
            nalazi_odr.append({"nalaz_id": n["id"], "odredba_id": oid, "uloga": uloga, "verzija": r["verzija"],
                               "tekst_hash": r.get("tekstHash"), "tekst_hash_aktuelan": aktuelan})
    def dodaj_kandidata(k: dict, oblast: str | None, alat: str) -> None:
        a, b = ("visa", "niza") if k["odnos"] == "vertikalni" else ("prva", "druga")
        prvi, drugi = k.get("visa") or k.get("prva"), k.get("niza") or k.get("druga")
        ocena = ocene_llm.get(k["id"])
        # heš po oznaci odredbe: ne zavisi od toga koja je strana „prva“
        zastarela = bool(ocena) and ocena.get("tekst_hash") != {prvi["id"]: prvi.get("tekst_hash"),
                                                                 drugi["id"]: drugi.get("tekst_hash")}
        ocena_stanje["bez_ocene" if not ocena or zastarela else "ocenjeno"] += 1
        if ocena and not zastarela and ocena["ocena"] == "nije-ista-materija":
            return  # LLM je odbacio kandidata
        if zastarela:
            status, opis = "llmZastarela", (f"Tekst odredbe se promenio posle LLM ocene; ranija ocena "
                                            f"({ocena['ocena']}): {ocena['obrazlozenje']} Signal pretrage: {k['opis']}")
        elif ocena:
            status = {"kolizija": "llmKolizija", "razlika-dopustena": "llmRazlika"}[ocena["ocena"]]
            opis = ocena["obrazlozenje"]
            if ocena["pravilo"] == "lex superior" and ocena["ocena"] == "kolizija":
                opis += " Pravilo: lex superior, primenjuje se odredba višeg akta."
            elif ocena["pravilo"] != "nijedno":
                opis += f" Pravilo: {ocena['pravilo']}."
        else:
            status, opis = "kandidat", k["opis"]
        dokaz, dokaz_url = None, f"{GITHUB}{alat}"
        bp = brojcani.get(k["id"])
        if bp and not zastarela:
            # Lean dokazuje odnos vrednosti odnosno organa; pravilo razrešavanja ostaje LLM ocena
            dokaz, dokaz_url = bp["dokaz"], f"{GITHUB}lean/SerbianLaw/Kolizije/{bp['modul']}.lean"
            opis = f"{opis} {lean_recenica(bp, k['odnos'] == 'vertikalni')}"
        nalazi.append({"id": k["id"], "izvor": "llm" if ocena else "heuristika", "status": status,
                       "vrsta": k["odnos"], "tema": k.get("tema") or ", ".join(k.get("signali", [])),
                       "oblast": oblast, "opis": opis,
                       "dokaz": dokaz, "dokaz_url": dokaz_url})
        for uloga, x in ((a, prvi), (b, drugi)):
            nalazi_odr.append({"nalaz_id": k["id"], "odredba_id": x["id"], "uloga": uloga, "verzija": x.get("verzija"),
                               "tekst_hash": None, "tekst_hash_aktuelan": None})

    ocene_putanja = ROOT / "kolizije" / "ocene-llm.json"
    ocene_json = json.loads(ocene_putanja.read_text(encoding="utf-8")) if ocene_putanja.exists() else {}
    ocene_llm = {o["id"]: o for o in ocene_json.get("ocene", [])}
    ocena_stanje = {"ocenjeno": 0, "bez_ocene": 0}
    brojcani = {}
    for ime, modul in (("lean-brojcani.json", "Brojcani"), ("lean-nadleznosti.json", "Nadleznosti")):
        putanja = ROOT / "kolizije" / ime
        if putanja.exists():
            brojcani |= {p["id"]: p | {"modul": modul} for p in json.loads(putanja.read_text(encoding="utf-8"))["parovi"]}
    kandidati = json.loads((ROOT / "kolizije" / "kandidati.json").read_text(encoding="utf-8"))["kandidati"]
    for k in kandidati:
        dodaj_kandidata(k, "izbori", "alati/kandidati_kolizija.py")
    vec_ima = {n["id"] for n in nalazi}
    for ime in ("kandidati-korpus.json", "kandidati-podzakonski.json"):
        putanja = ROOT / "kolizije" / ime
        if not putanja.exists():
            continue
        fajl = json.loads(putanja.read_text(encoding="utf-8"))
        for k in fajl["kandidati"]:
            if k["id"] not in vec_ima and k["prva"]["id"] in ids and k["druga"]["id"] in ids:
                dodaj_kandidata(k, k["oblast"], fajl["generisano_alatom"])
                vec_ima.add(k["id"])
        kandidati = kandidati + fajl["kandidati"]

    # --- stanje ažurnosti (prikazuje se u svakom odgovoru servera)
    def kljuc_gl(broj: str) -> tuple[int, int]:
        n, god = broj.split("/")
        return int(god), int(n)

    najnoviji = max(glasnici, key=lambda g: kljuc_gl(g["broj"]))
    # do kog broja je Glasnik pregledan (alati/prati_glasnik.py); može biti noviji od najnovijeg broja u
    # korpusu, jer pregledani brojevi ne moraju da donesu akt koji ulazi u korpus
    pregledani = [json.loads(p.read_text(encoding="utf-8"))["do_broja"]
                  for p in sorted((ROOT / "registar" / "pracenje").glob("*.json"))]
    meta_rows_stanje = {
        "azurirano": max(a["preuzeto"] for a in akti),
        "najnoviji_glasnik": najnoviji["broj"],
        "najnoviji_glasnik_datum": najnoviji["datum_objave"],
        "najnoviji_glasnik_akt": najnoviji["akt_id"],
        "pracenje_glasnika": max(pregledani, key=kljuc_gl, default=None),
    }

    # --- meta
    meta_rows = {
        **meta_rows_stanje,
        # LLM ocena kolizija radi se lokalno (docs/kolizije-korpus.md); sajt upozorava kad zaostaje
        "ocene_llm_azurirano": ocene_json.get("azurirano"),
        "ocene_llm_ocenjeno": str(ocena_stanje["ocenjeno"]),
        "ocene_llm_bez_ocene": str(ocena_stanje["bez_ocene"]),
        "izgradjeno": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "git_commit": git_commit(),
        # isti otisak upisuje vektori_lokalno.py u vektori_meta; objavi.py i /api/v1/stanje ih porede
        "otisak_korpusa": otisak_stavova(stavovi_emb),
        # sajt i baza iz istih ulaza (i nalazi, registar, Lean), ne samo isti tekst
        "otisak_ulaza": otisak_ulaza(),
        # druga šema od one u bazi: objava ne može da upiše samo izmene (skripte/izmene.py)
        "otisak_seme": otisak_seme(SEMA),
        "embedding_model": "@cf/baai/bge-m3",
        "embedding_dim": str(EMBEDDING_DIM),
        "napomena": "Prečišćeni tekstovi su nezvanični; merodavan je tekst objavljen u Službenom glasniku RS.",
    }

    # --------------------------------------------------------------- SQL
    linije = [SEMA]

    otisci = Otisci()

    def ins(tabela: str, redovi: list[dict], kolone: list[str]) -> None:
        nizovi = [tuple(r[k] for k in kolone) for r in redovi]
        linije.extend(naredbe_ins(tabela, kolone, nizovi))
        if tabela in KORPUS.po_aktu:
            # id akta je u akt_id / id, a kod ostalih je prvi deo id-ja odredbe (`akt/cl-…`)
            polje = next(k for k in ("akt_id", "izvor_id", "odredba_id", "id") if k in kolone)
            for r, n in zip(redovi, nizovi):
                otisci.dodaj(r[polje].split("/", 1)[0], tabela, n)

    ins("meta", [{"kljuc": k, "vrednost": v} for k, v in meta_rows.items()], ["kljuc", "vrednost"])
    ins("akti", akti, list(akti[0].keys()))
    ins("glasnici", glasnici, list(glasnici[0].keys()))
    ins("odredbe", odredbe, list(odredbe[0].keys()))
    ins("verzije", verzije, list(verzije[0].keys()))
    ins("odredbe_fts", [{"rowid": r, "tekst": t, "naslov": n} for r, t, n in fts], ["rowid", "tekst", "naslov"])
    if upucivanja:
        ins("upucivanja", upucivanja, ["izvor_id", "cilj_akt", "cilj_clan", "cilj_stav", "cilj_tacka", "cilj_id",
                                       "izraz", "nacin"])
    if pojmovi:
        ins("pojmovi", pojmovi, ["pojam", "pojam_norm", "odredba_id", "definicija", "vrsta"])
    ins("nalazi", nalazi, list(nalazi[0].keys()))
    ins("nalazi_odredbe", nalazi_odr, list(nalazi_odr[0].keys()))
    if lean_ref:
        ins("lean_reference", lean_ref, list(lean_ref[0].keys()))
    if osnov:
        ins("osnov_donosenja", osnov, ["akt_id", "osnov_akt", "naziv", "clanovi", "izvor"])
    linije.extend(naredbe_ins("otisci_akata", ["akt_id", "baza", "otisci"], otisci.redovi(baze)))
    with (BUILD / "korpus.sql").open("w", encoding="utf-8", newline="\n") as f:
        f.writelines(l + "\n" for l in linije)

    # Lokalna SQLite kopija: provera da SQL radi + merenje veličine.
    db_path = BUILD / "korpus.sqlite"
    db_path.unlink(missing_ok=True)
    con = sqlite3.connect(db_path)
    # sqlite3 prima najviše 1 GB po pozivu, a `executescript` sam zatvara otvorenu transakciju:
    # naredbe se izvršavaju u grupama, svaka grupa je jedna transakcija
    grupa, vel = [], 0
    for k, l in enumerate(linije, 1):
        grupa.append(l)
        vel += len(l)
        if vel > 50_000_000 or k == len(linije):
            con.executescript("\n".join(["BEGIN;", *grupa, "COMMIT;"]))
            grupa, vel = [], 0
    con.execute("VACUUM")
    con.close()

    with (BUILD / "stavovi.jsonl").open("w", encoding="utf-8", newline="\n") as f:
        for s in stavovi_emb:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    nerazreseno = sum(1 for u in upucivanja if not u["cilj_id"])
    stat = {
        "stanje": meta_rows_stanje,
        "otisak_korpusa": meta_rows["otisak_korpusa"],
        "otisak_ulaza": meta_rows["otisak_ulaza"],
        "git_commit": meta_rows["git_commit"],
        "akata": len(akti),
        "clanova": sum(1 for o in odredbe if o["nivo"] == "clan"),
        "stavova": sum(1 for o in odredbe if o["nivo"] == "stav"),
        "tacaka": sum(1 for o in odredbe if o["nivo"] == "tacka"),
        "upucivanja": len(upucivanja),
        "upucivanja_nerazresena": nerazreseno,
        "pojmova": len(pojmovi),
        "nalaza_lean": len(lean_nalazi),
        "nalaza_heuristika": len(kandidati),
        "lean_referenci": len(lean_ref),
        "d1_bajtova": db_path.stat().st_size,
        "sql_bajtova": (BUILD / "korpus.sql").stat().st_size,
        "vektora": len(stavovi_emb),
        "embedding_dim": EMBEDDING_DIM,
        "uskladistenih_dimenzija": len(stavovi_emb) * EMBEDDING_DIM,
        "znakova_za_embedding": sum(len(s["tekst"]) for s in stavovi_emb),
    }
    (BUILD / "statistika.json").write_text(json.dumps(stat, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(stat, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
