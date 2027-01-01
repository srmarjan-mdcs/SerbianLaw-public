#!/usr/bin/env python3
"""Gradi statički sajt za pregled korpusa propisa (Cloudflare Pages).

Ulaz: ista baza koju koristi MCP server (mcp/build/korpus.sqlite, pravi je
mcp/skripte/izgradi_indeks.py), clanovi.json iz korpusa (za delove, glave i
odeljke) i git istorija (za „Šta je novo“).

Izlaz: sajt/dist/ (ne ide u git)
  index.html                 pretraga (po smislu i po rečima preko /api/v1/pretraga)
  propisi/index.html         spisak akata
  propisi/<akt>/index.html   ceo propis po članovima, sidro za svaki član, stav i tačku
  nalazi/index.html          Lean nalazi i heuristički kandidati sa citatima
  novo/index.html, novo/rss.xml   nedeljni pregled obrađenih brojeva Sl. glasnika i nalaza
  o-projektu/index.html, 404.html
  stanje.json, pretraga.json (rezervna pretraga u pregledaču), assets/

Pokretanje (iz korena repozitorijuma):
  python3 sajt/izgradi.py              # prvo gradi indeks, pa sajt
  python3 sajt/izgradi.py --bez-indeksa
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from collections import defaultdict
from email.utils import format_datetime
from pathlib import Path

SAJT = Path(__file__).resolve().parent
ROOT = SAJT.parent
MCP = ROOT / "mcp"
DIST = SAJT / "dist"
sys.path.insert(0, str(ROOT / "alati"))
import bez_clanova  # noqa: E402
import istorija  # noqa: E402
GITHUB = "https://github.com/srmarjan-mdcs/SerbianLaw-public"
MCP_ADRESA = os.environ.get("MCP_ADRESA") or "https://serbianlaw-mcp.lawgika.workers.dev/mcp"

# Ime sajta je samo ovde (i u NAZIV_SAJTA pri izgradnji): „Lawgika“ ili drugo.
NAZIV = os.environ.get("NAZIV_SAJTA") or "Lawgika"
PODNASLOV = "propisi Srbije, član po član"
# Javna adresa sajta (za RSS i kanonske linkove); bez kose crte na kraju.
ADRESA = os.environ.get("ADRESA_SAJTA", "https://lawgika.pages.dev").rstrip("/")

# Rezervna pretraga u pregledaču pravi se samo dok je korpus mali.
PRETRAGA_JSON_MAX = 4_000_000
# Cloudflare Pages ne prima fajl veći od 25 MiB; izgradnja pada ranije, a ne tek pri deploy-u.
PAGES_MAX_BAJTOVA = 25 * 2**20

STATUSI = {
    "saglasno": ("Saglasno", "zeleno"),
    "razlikaDopustena": ("Dopuštena razlika", "sivo"),
    "kandidatZaOcenu": ("Kandidat za pravnu ocenu", "zuto"),
    "anomalija": ("Anomalija", "zuto"),
    "pravnaPraznina": ("Pravna praznina", "zuto"),
    "kolizija": ("Kolizija", "crveno"),
    "llmKolizija": ("LLM: verovatna kolizija", "crveno"),
    "llmRazlika": ("LLM: dopuštena razlika", "sivo"),
    "llmZastarela": ("LLM ocena zastarela", "zuto"),
    "kandidat": ("Heuristički kandidat", "sivo"),
    "neMozeSeOceniti": ("Ne može se oceniti", "sivo"),
}
IZVORI_NALAZA = {
    "lean": "Potvrđeno u Lean-u: tvrdnja o tekstu je formalno dokazana.",
    "llm": "Ocena jezičkog modela: nije dokaz ni pravno mišljenje.",
    "heuristika": "Predlog pretrage: slični stavovi sa različitim brojem ili modalnošću; još nije ocenjen.",
}
ULOGE = {"visa": "Viša norma", "niza": "Niža norma", "prva": "Prva odredba", "druga": "Druga odredba", "odredba": "Odredba"}
VRSTE_AKATA = {"ustav": "Ustav", "ustavni_zakon": "Ustavni zakoni", "zakon": "Zakoni", "zakonik": "Zakonici", "uredba": "Uredbe", "pravilnik": "Pravilnici", "odluka": "Odluke",
               "uputstvo": "Uputstva", "naredba": "Naredbe", "kodeks": "Kodeksi"}
MESECI = ["januar", "februar", "mart", "april", "maj", "jun", "jul", "avgust", "septembar", "oktobar", "novembar", "decembar"]

e = html.escape


# --------------------------------------------------------------------------- pomoćno


def datum_sr(iso: str | None) -> str:
    """2026-12-05 → 5. 12. 2026."""
    if not iso:
        return "nepoznat"
    d = dt.date.fromisoformat(iso[:10])
    return f"{d.day}. {d.month}. {d.year}."


def azurnost_glasnika(m: dict) -> str:
    """Najnoviji broj u korpusu i, ako je Glasnik pregledan i dalje, do kog broja (HTML)."""
    u_bazi = f"najnoviji propis u bazi je iz „Sl. glasnika RS“ br. {e(m.get('najnoviji_glasnik') or '?')}"
    if m.get("pracenje_glasnika"):
        u_bazi += f", a Glasnik je pregledan zaključno sa br. {e(m['pracenje_glasnika'])}"
    return f"{u_bazi}. Izmene objavljene posle toga nisu uključene."


def sidro(odredba_id: str) -> str:
    """zinp/cl-60/st-2 → cl-60-st-2 (HTML id na stranici akta)."""
    return odredba_id.split("/", 1)[1].replace("/", "-") if "/" in odredba_id else odredba_id


def url_odredbe(odredba_id: str) -> str:
    akt = odredba_id.split("/", 1)[0]
    return f"/propisi/{akt}/" + (f"#{sidro(odredba_id)}" if "/" in odredba_id else "")


def kljuc_glasnika(broj: str) -> tuple[int, int]:
    m = re.match(r"(\d+)/(\d{4})", broj or "")
    return (int(m.group(2)), int(m.group(1))) if m else (0, 0)


def oznaka_ponavljanja(odredba_id: str) -> str:
    n = bez_clanova.ponavljanje_iz_id(odredba_id)
    return f" ({n}. pojavljivanje u tekstu)" if n else ""


def oznaka(akt: dict, o: dict) -> str:
    """Ista oznaka kao u API-ju (mcp/src/upiti.ts, oznakaOdredbe)."""
    if o.get("samostalni_glasnik"):
        s = f"{akt['naziv']}, samostalni član {o['clan']}. zakona o izmenama („Sl. glasnik RS“, br. {o['samostalni_glasnik']})"
    else:
        jedinica = bez_clanova.jedinica_iz_id(o["id"])
        naziv = bez_clanova.naziv_jedinice({"jedinica": jedinica, "broj": o["clan"]})
        s = f"{akt['naziv']}, {naziv[0].lower()}{naziv[1:]}" + ("" if jedinica == "tekst" else ".")
    s += oznaka_ponavljanja(o["id"])
    if o.get("stav"):
        s += f" stav {o['stav']}."
    if o.get("tacka"):
        s += f" tačka {o['tacka']})"
    return s


def oznaka_stava(k: "Korpus", odredba_id: str) -> str:
    """Oznaka bez naziva akta („član 2. stav 3.“); app.js dodaje naziv i glasnik sa #tekst-akta."""
    o = k.odredbe[odredba_id]
    akt = k.akti[o["akt_id"]]
    return oznaka(akt, o)[len(akt["naziv"]) + 2:]


def glasnik_oznaka(gl: list[dict]) -> str:
    b = [g["broj"] for g in gl]
    if not b:
        return ""
    lista = b[0] if len(b) == 1 else f"{', '.join(b[:-1])} i {b[-1]}"
    return f"„Sl. glasnik RS“, br. {lista}"


def znacka(status: str) -> str:
    tekst, boja = STATUSI.get(status, (status, "sivo"))
    return f'<span class="znacka {boja}">{e(tekst)}</span>'


# --------------------------------------------------------------------------- podaci


PONOVLJENA_POLJA = ("akt_id", "clan_id", "nivo", "clan", "naslov", "glava", "samostalni_glasnik")


class Korpus:
    def __init__(self, baza: Path):
        db = sqlite3.connect(baza)
        db.row_factory = sqlite3.Row
        q = lambda sql: [dict(r) for r in db.execute(sql)]  # noqa: E731
        self.meta = {r["kljuc"]: r["vrednost"] for r in q("SELECT * FROM meta")}
        self.akti = {a["id"]: a for a in q("SELECT * FROM akti ORDER BY polozaj, naziv")}
        self.glasnici: dict[str, list[dict]] = defaultdict(list)
        for g in q("SELECT * FROM glasnici ORDER BY akt_id, redosled"):
            self.glasnici[g["akt_id"]].append(g)
        # rb daje redosled samo unutar akta; akti idu redom kojim su upisani
        self.odredbe = {}
        for r in db.execute("SELECT o.* FROM akti a CROSS JOIN odredbe o ON o.akt_id = a.id ORDER BY a.rowid, o.rb"):
            o = dict(r)
            for polje in PONOVLJENA_POLJA:  # ista vrednost u hiljadama redova: jedan objekat u memoriji
                if o[polje] is not None:
                    o[polje] = sys.intern(o[polje])
            self.odredbe[o["id"]] = o
        self.verzije: dict[str, list[dict]] = defaultdict(list)
        # verzije.tekst je NULL kad je isti kao važeći tekst odredbe (ne čuva se dvaput)
        for r in db.execute("SELECT odredba_id, verzija, vazi_od, vazi_od_tacno, vazi_do, tekst_hash, tekst "
                            "FROM verzije ORDER BY odredba_id, vazi_od"):
            if r["odredba_id"] not in self.odredbe:
                continue
            v = dict(r)
            if v["tekst"] is None:
                v["tekst"] = self.odredbe[v["odredba_id"]]["tekst"]
            self.verzije[v["odredba_id"]].append(v)
        # stavovi sa ranijim tekstom ili tačnim datumom, po aktu (strana akta ne sme da prolazi kroz ceo korpus)
        self.verzije_akta: dict[str, dict[str, list[dict]]] = defaultdict(dict)
        for i, vs in self.verzije.items():
            if (len(vs) > 1 or vs[0]["vazi_od_tacno"]) and self.odredbe[i]["nivo"] == "stav":
                self.verzije_akta[i.split("/", 1)[0]][i] = vs
        self.upucivanja = q("SELECT * FROM upucivanja")
        self.nalazi = {n["id"]: n for n in q("SELECT * FROM nalazi ORDER BY izvor DESC, id")}
        self.nalazi_odredbe = q("SELECT * FROM nalazi_odredbe")
        self.lean = q("SELECT * FROM lean_reference")
        # podzakonski akt → osnov donošenja i obrnuto (baza izgrađena pre ove tabele je nema)
        imaosnov = db.execute("SELECT 1 FROM sqlite_master WHERE name = 'osnov_donosenja'").fetchone()
        self.osnov: dict[str, list[dict]] = defaultdict(list)
        self.na_osnovu: dict[str, list[str]] = defaultdict(list)
        for o in q("SELECT * FROM osnov_donosenja ORDER BY rowid") if imaosnov else []:
            self.osnov[o["akt_id"]].append(o)
            if o["osnov_akt"]:
                self.na_osnovu[o["osnov_akt"]].append(o["akt_id"])
        self.ocene: dict[str, list[dict]] = defaultdict(list)
        for f in sorted((ROOT / "kolizije" / "ocene").glob("*/*.json")):
            self.ocene[f.parent.name].append(json.loads(f.read_text(encoding="utf-8")))
        # Indeksi po članu, da izgradnja bude linearna i za ceo korpus.
        self.upuc_iz: dict[str, list[dict]] = defaultdict(list)
        self.upuc_ka: dict[str, list[dict]] = defaultdict(list)
        for u in self.upucivanja:
            izvor_clan = self.clan_od(u["izvor_id"])
            self.upuc_iz[izvor_clan].append(u)
            if u["cilj_id"]:
                cilj_clan = self.clan_od(u["cilj_id"])
                if cilj_clan != izvor_clan:
                    self.upuc_ka[cilj_clan].append(u)
        self.nalazi_clana: dict[str, set[str]] = defaultdict(set)
        for no in self.nalazi_odredbe:
            self.nalazi_clana[self.clan_od(no["odredba_id"])].add(no["nalaz_id"])
        self.lean_clana: dict[str, list[dict]] = defaultdict(list)
        for r in self.lean:
            self.lean_clana[self.clan_od(r["odredba_id"])].append(r)
        self.broj_clanova: dict[str, int] = defaultdict(int)
        self.broj_stavova: dict[str, int] = defaultdict(int)
        for o in self.odredbe.values():
            if o["nivo"] == "clan":
                self.broj_clanova[o["akt_id"]] += 1
            elif o["nivo"] == "stav":
                self.broj_stavova[o["akt_id"]] += 1

    def clanovi(self, akt_id: str) -> dict:
        """Struktura akta; čita se tek za njegovu stranicu (ceo korpus u memoriji je više GB)."""
        return json.loads((ROOT / self.akti[akt_id]["putanja"] / "clanovi.json").read_text(encoding="utf-8"))

    def clan_od(self, odredba_id: str) -> str:
        o = self.odredbe.get(odredba_id)
        return o["clan_id"] if o else odredba_id


# --------------------------------------------------------------------------- „Šta je novo“ iz git istorije


def novosti(k: Korpus) -> list[dict]:
    """Događaji iz istorije repozitorijuma: kada je akt dodat, kada je obrađen
    novi broj Sl. glasnika (prvi put upisan u meta.json) i kada je objavljen
    nalaz. Datum je datum commit-a (dan obrade), ne dan objave glasnika."""
    putanja_akt = {a["putanja"]: a["id"] for a in k.akti.values()}
    try:
        izlaz = subprocess.run(
            ["git", "-C", str(ROOT), "log", "--reverse", "--no-renames", "--format=@@%cs", "-p", "--unified=0",
             # samo meta.json: izmene celih tekstova korpusa su stotine MB, a ovde se ne koriste
             "--", ":(glob)propisi/**/meta.json", "kolizije/nalazi-lean.json"],
            capture_output=True, text=True, check=True, encoding="utf-8",
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        izlaz = ""

    dogadjaji: list[dict] = []
    videno: set[tuple] = set()
    datum, fajl, nov_fajl = None, None, False
    for linija in izlaz.splitlines():
        if linija.startswith("@@") and not linija.startswith("@@ "):
            datum = linija[2:].strip()
            continue
        if linija.startswith("--- "):
            nov_fajl = linija.strip() == "--- /dev/null"
            continue
        if linija.startswith("+++ "):
            fajl = linija[6:] if linija.startswith("+++ b/") else None
            if fajl and fajl.endswith("/meta.json") and nov_fajl:
                akt = putanja_akt.get(fajl[: -len("/meta.json")])
                if akt and ("akt", akt) not in videno:
                    videno.add(("akt", akt))
                    # svi glasnici novog akta ulaze kao deo ovog događaja
                    for g in k.glasnici[akt]:
                        videno.add(("gl", akt, g["broj"]))
                    a = k.akti[akt]
                    dogadjaji.append({"datum": datum, "vrsta": "akt", "akt": akt,
                                      "naslov": f"Dodat u korpus: {a['naziv']}",
                                      "opis": f"Prečišćen tekst zaključno sa „Sl. glasnikom RS“ {a['verzija']}.",
                                      "link": f"/propisi/{akt}/"})
            continue
        if not linija.startswith("+") or not fajl or not datum:
            continue
        if fajl.endswith("/meta.json"):
            akt = putanja_akt.get(fajl[: -len("/meta.json")])
            m = re.search(r'"broj":\s*"(\d+/\d{4})"', linija)
            if akt and m and ("gl", akt, m.group(1)) not in videno:
                videno.add(("gl", akt, m.group(1)))
                g = next((x for x in k.glasnici[akt] if x["broj"] == m.group(1)), None)
                objava = f", objavljen {datum_sr(g['datum_objave'])}" if g and g["datum_objave"] else ""
                dogadjaji.append({"datum": datum, "vrsta": "glasnik", "akt": akt, "glasnik": m.group(1),
                                  "naslov": f"Obrađen „Sl. glasnik RS“ {m.group(1)}",
                                  "opis": f"{(g or {}).get('opis') or 'Izmene'}: {k.akti[akt]['naziv']}{objava}.",
                                  "link": f"/propisi/{akt}/"})
        elif fajl == "kolizije/nalazi-lean.json":
            m = re.search(r'"id":\s*"(K-\d+)"', linija)
            if m and ("nalaz", m.group(1)) not in videno and m.group(1) in k.nalazi:
                videno.add(("nalaz", m.group(1)))
                n = k.nalazi[m.group(1)]
                dogadjaji.append({"datum": datum, "vrsta": "nalaz", "nalaz": n["id"],
                                  "naslov": f"Nalaz {n['id']}: {STATUSI.get(n['status'], (n['status'],))[0].lower()}",
                                  "opis": n["opis"], "link": f"/nalazi/#{n['id']}"})

    if not dogadjaji:  # bez git istorije (npr. arhiva izvornog koda): datumi preuzimanja
        for a in k.akti.values():
            dogadjaji.append({"datum": a["preuzeto"], "vrsta": "akt", "akt": a["id"],
                              "naslov": f"Tekst preuzet sa PIS-a: {a['naziv']}",
                              "opis": f"Zaključno sa „Sl. glasnikom RS“ {a['verzija']}.", "link": f"/propisi/{a['id']}/"})
    return dogadjaji


def po_nedeljama(dogadjaji: list[dict]) -> list[dict]:
    nedelje: dict[tuple[int, int], dict] = {}
    for d in dogadjaji:
        dan = dt.date.fromisoformat(d["datum"])
        god, ned, _ = dan.isocalendar()
        n = nedelje.setdefault((god, ned), {
            "id": f"n-{god}-{ned:02d}",
            "od": dan - dt.timedelta(days=dan.weekday()),
            "do": dan + dt.timedelta(days=6 - dan.weekday()),
            "dogadjaji": [],
        })
        n["dogadjaji"].append(d)
    redosled = {"glasnik": 0, "akt": 1, "nalaz": 2}
    for n in nedelje.values():
        n["dogadjaji"].sort(key=lambda d: (d["datum"], redosled[d["vrsta"]]), reverse=True)
    return [nedelje[k] for k in sorted(nedelje, reverse=True)]


def opseg(n: dict) -> str:
    return f"{n['od'].day}. {n['od'].month}. – {n['do'].day}. {n['do'].month}. {n['do'].year}."


# --------------------------------------------------------------------------- šablon


IKONE = {
    "pretraga": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    "propisi": '<path d="M5 4h11l3 3v13H5z"/><path d="M8 10h8M8 14h8"/>',
    "nalazi": '<path d="M12 3l8 4v5c0 5-3.5 8-8 9-4.5-1-8-4-8-9V7z"/>',
    "novo": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10 21h4"/>',
    "rss": '<path d="M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="1.5"/>',
}


def ikona(ime: str, velicina: int = 22) -> str:
    return (f'<svg width="{velicina}" height="{velicina}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{IKONE[ime]}</svg>')


def logo() -> str:
    if NAZIV == "Lawgika":
        ime = '<span class="ime serif"><span class="akcenat">Law</span>gika</span>'
    else:
        ime = f'<span class="ime">{e(NAZIV)}</span>'
    return (f'<a class="logo" href="/">{ime}<span class="podnaslov">{e(PODNASLOV)}</span></a>')


NAV = [("pretraga", "/", "Pretraga"), ("propisi", "/propisi/", "Propisi"), ("nalazi", "/nalazi/", "Nalazi"), ("novo", "/novo/", "Šta je novo")]


def strana(k: Korpus, naslov: str, telo: str, aktivno: str = "", opis: str = "", putanja: str = "/", glava: str = "") -> str:
    meni = "".join(
        f'<a href="{href}"{" aria-current=\"page\"" if kljuc == aktivno else ""}>{e(tekst)}</a>' for kljuc, href, tekst in NAV
    )
    donji = "".join(
        f'<a href="{href}"{" aria-current=\"page\"" if kljuc == aktivno else ""}>{ikona(kljuc)}<span>{e(tekst if kljuc != "novo" else "Novo")}</span></a>'
        for kljuc, href, tekst in NAV
    )
    pun_naslov = f"{naslov} · {NAZIV}" if naslov != NAZIV else NAZIV
    m = k.meta
    pracenje = (f'<strong>Službeni glasnik pregledan zaključno sa br. {e(m["pracenje_glasnika"])}</strong>\n'
                if m.get("pracenje_glasnika") else "")
    return f"""<!doctype html>
<html lang="sr-Latn">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(pun_naslov)}</title>
<meta name="description" content="{e(opis or 'Propisi Republike Srbije po članovima, sa citatima, verzijama i nalazima usklađenosti.')}">
<link rel="canonical" href="{e(ADRESA + putanja)}">
<link rel="alternate" type="application/rss+xml" title="{e(NAZIV)}: Šta je novo" href="/novo/rss.xml">
<link rel="stylesheet" href="/assets/stil.css">
<script src="/assets/app.js" defer></script>
{glava}</head>
<body>
<a class="preskoci" href="#sadrzaj">Pređi na sadržaj</a>
<header class="zaglavlje">
<div class="okvir red">
{logo()}
<nav class="meni" aria-label="Glavni meni">{meni}<a href="/o-projektu/"{' aria-current="page"' if aktivno == "o" else ""}>O sajtu</a></nav>
</div>
</header>
<div class="stanje" role="status">
<div class="okvir red">
<strong>Baza ažurirana: {e(datum_sr(m.get('azurirano')))}</strong>
{pracenje}<span>Najnoviji propis u bazi: „Sl. glasnik RS“ {e(m.get('najnoviji_glasnik') or '?')}</span>
<a href="/stanje/">Stanje po aktu</a>
</div>
</div>
<main id="sadrzaj" class="okvir">
{telo}
</main>
<footer class="podnozje">
<div class="okvir">
<p><strong>Ovo nije pravni savet.</strong> Tekstovi su redakcijski prečišćeni iz Pravno-informacionog sistema RS (nezvanični);
merodavan je samo tekst objavljen u „Službenom glasniku Republike Srbije“. Sajt prikazuje tekst i citate, ne tumači propise.</p>
<p><a href="{GITHUB}">Izvorni kod i podaci</a> · <a href="/novo/rss.xml">RSS</a> · <a href="/o-projektu/">O sajtu</a> · <a href="/mcp/">MCP server</a> · <a href="/provera-predloga/">Provera predloga</a></p>
</div>
</footer>
<nav class="donji-meni" aria-label="Glavni meni (mobilni)">{donji}</nav>
</body>
</html>
"""


# --------------------------------------------------------------------------- stranice


def strana_pretraga(k: Korpus, nedelje: list[dict]) -> str:
    akti_opcije = "".join(f'<option value="{e(a["id"])}">{e(a["naziv"])}</option>' for a in k.akti.values())
    br_cl = sum(k.broj_clanova.values())
    br_st = sum(k.broj_stavova.values())
    novo = ""
    if nedelje:
        n = nedelje[0]
        stavke = "".join(f'<li><a href="{e(d["link"])}"><b>{e(d["naslov"])}</b></a><br>{e(d["opis"])}</li>' for d in n["dogadjaji"][:4])
        novo = f"""<section class="kartica" aria-labelledby="novo-n">
<div class="red razmak"><h2 id="novo-n">Šta je novo</h2><a class="mali red" href="/novo/rss.xml">{ikona('rss', 14)} RSS</a></div>
<p class="sivo mali">Nedelja {e(opseg(n))}</p>
<ul class="lista">{stavke}</ul>
<p class="mali"><a href="/novo/">Sve nedelje</a></p>
</section>"""
    broj = defaultdict(int)
    for n in k.nalazi.values():
        broj[n["status"]] += 1
    plocice = "".join(
        f'<a class="plocica {STATUSI.get(s, (s, "sivo"))[1]}" href="/nalazi/#{"kolizije" if s == "llmKolizija" else "oblasti" if s.startswith("llm") or s == "kandidat" else "lean"}">'
        f'<b>{c}</b><span>{e(oznaka_plocice(s))}</span></a>'
        for s, c in sorted(broj.items(), key=lambda x: list(STATUSI).index(x[0]) if x[0] in STATUSI else 99)
    )
    telo = f"""
<div class="uvod">
<h1>Propisi Republike Srbije, član po član</h1>
<p>Pretražite zakone i podzakonske akte po rečima ili po smislu. Piše se ćirilicom ili latinicom, sa kvačicama ili bez njih.</p>
</div>
<form class="pretraga kartica" role="search" action="/" method="get" id="forma-pretrage">
<div class="red">
<label class="skriveno" for="q">Upit</label>
<input id="q" name="q" type="search" required minlength="2" maxlength="500" autocomplete="off" placeholder="npr. rok za raspisivanje izbora">
<button class="dugme glavno" type="submit">Pretraži</button>
</div>
<div class="red opcije">
<fieldset class="prekidac"><legend class="skriveno">Način pretrage</legend>
<label><input type="radio" name="rezim" value="semanticki" checked><span>Po smislu</span></label>
<label><input type="radio" name="rezim" value="tekst"><span>Po rečima</span></label>
<label><input type="radio" name="rezim" value="hibrid"><span>Oba</span></label>
</fieldset>
<label class="red">Akt <select name="akt"><option value="">Svi akti</option>{akti_opcije}</select></label>
</div>
</form>
<div class="dve-kolone">
<section class="glavna" aria-live="polite" id="rezultati">
<p class="sivo">U bazi je {len(k.akti)} akata, {br_cl} članova i {br_st} stavova. <a href="/propisi/">Pregled svih propisa</a></p>
</section>
<aside class="bocna">
{novo}
<section class="kartica" aria-labelledby="nal-n">
<h2 id="nal-n">Nalazi usklađenosti</h2>
<div class="plocice">{plocice}</div>
<p class="mali sivo">Svaki nalaz ima citate obe odredbe; potvrđeni imaju Lean teoremu, a ostale je ocenio jezički model. <a href="/nalazi/">Svi nalazi</a></p>
</section>
</aside>
</div>
"""
    return strana(k, NAZIV, telo, "pretraga", putanja="/")


def oznaka_plocice(status: str) -> str:
    """„Saglasno“ → „saglasno“, ali „LLM: dopuštena razlika“ ostaje sa velikim LLM."""
    t = STATUSI.get(status, (status,))[0]
    return t if t.startswith("LLM") else t.lower()


def strana_propisi(k: Korpus) -> str:
    grupe: dict[str, list[dict]] = defaultdict(list)
    for a in k.akti.values():
        grupe[a["vrsta"]].append(a)
    delovi = []
    for vrsta, akti in grupe.items():
        stavke = []
        for a in akti:
            br = k.broj_clanova[a["id"]]
            stavke.append(f"""<li class="kartica">
<h3><a href="/propisi/{e(a['id'])}/">{e(a['naziv'])}</a></h3>
<p class="mali sivo">{e(glasnik_oznaka(k.glasnici[a['id']]))} · {br} članova · tekst zaključno sa {e(a['verzija'])}</p>
</li>""")
        delovi.append(f'<h2>{e(VRSTE_AKATA.get(vrsta, vrsta.capitalize()))}</h2><ul class="akti">{"".join(stavke)}</ul>')
    telo = f'<h1>Propisi</h1><p class="sivo">Svi akti u korpusu. Svaki član, stav i tačka imaju stalan link.</p>{"".join(delovi)}'
    return strana(k, "Propisi", telo, "propisi", putanja="/propisi/")


def veze_clana(k: Korpus, clan_id: str, ids: set[str]) -> str:
    iz = k.upuc_iz.get(clan_id, [])
    ka = k.upuc_ka.get(clan_id, [])
    nalazi = sorted(k.nalazi_clana.get(clan_id, ()))
    lean = k.lean_clana.get(clan_id, [])
    verzije = sorted({v["verzija"] for i in ids for v in k.verzije.get(i, [])}, key=kljuc_glasnika, reverse=True)
    vise_verzija = [i for i in ids if len(k.verzije.get(i, [])) > 1]

    delovi, sazetak = [], []
    if iz or ka:
        sazetak.append(f"{len(iz) + len(ka)} upućivanja")
        def stavka(u: dict, smer: str) -> str:
            if smer == "iz":
                cilj = u["cilj_id"]
                if cilj and cilj in k.odredbe:
                    o = k.odredbe[cilj]
                    return f'<li><a href="{e(url_odredbe(cilj))}">{e(oznaka(k.akti[o["akt_id"]], o))}</a> <span class="sivo">„{e(u["izraz"])}“</span></li>'
                return f'<li>{e(u["izraz"])} <span class="sivo">(van korpusa)</span></li>'
            o = k.odredbe[u["izvor_id"]]
            return f'<li><a href="{e(url_odredbe(o["id"]))}">{e(oznaka(k.akti[o["akt_id"]], o))}</a></li>'
        if ka:
            delovi.append(f'<h4>Ka ovom članu ({len(ka)})</h4><ul>{"".join(stavka(u, "ka") for u in ka)}</ul>')
        if iz:
            delovi.append(f'<h4>Iz ovog člana ({len(iz)})</h4><ul>{"".join(stavka(u, "iz") for u in iz)}</ul>')
    if nalazi:
        sazetak.append(f"{len(nalazi)} {'nalaz' if len(nalazi) == 1 else 'nalaza'}")
        st = "".join(f'<li>{znacka(k.nalazi[n]["status"])} <a href="/nalazi/#{e(n)}">{e(n)}</a> {e(k.nalazi[n]["opis"])}</li>' for n in nalazi)
        delovi.append(f"<h4>Nalazi</h4><ul>{st}</ul>")
    if lean:
        sazetak.append("Lean")
        st = "".join(
            f'<li><a href="{e(r["url"])}">{e(r["lokacija"])}</a> · {e(sidro(r["odredba_id"]))} · '
            f'{"vezano za aktuelni tekst" if r["tekst_hash_aktuelan"] else "<b>tekst se promenio posle formalizacije</b>"}</li>'
            for r in lean)
        delovi.append(f"<h4>Formalizacija u Lean-u</h4><ul>{st}</ul>")
    tekst_ver = (f"Verzije u korpusu: {', '.join(verzije)}." if len(verzije) > 1
                 else f"U korpusu je tekst zaključno sa {verzije[0]}; ranije verzije još nisu preuzete." if verzije else "")
    uporedi = (f'<button type="button" class="dugme malo" data-uporedi="{e(clan_id)}">Uporedi verzije</button>'
               if vise_verzija else "")
    if not sazetak and not vise_verzija:
        return ""  # samo jedna verzija: to već piše u zaglavlju akta
    delovi.append(f'<h4>Verzije</h4><p>{e(tekst_ver)} {uporedi}</p>')
    if not sazetak:
        sazetak.append("verzije")
    return f'<details class="veze"><summary>Veze: {e(" · ".join(sazetak))}</summary><div class="veze-telo">{"".join(delovi)}</div></details>'


def pasusi(t: str | None) -> str:
    """Stav može imati više pasusa („Ko … , / kazniće se …“)."""
    return "".join(f"<p>{e(x)}</p>" for x in (t or "").split("\n") if x)


def _prelomi(t: str) -> str:
    """Tačka sa alinejama ispod sebe ima više redova."""
    return "<br>".join(e(x) for x in t.split("\n"))


def tekst_tacke(t) -> str:
    if isinstance(t, str):
        return f"<li>{_prelomi(t)}</li>"
    pod = t.get("podtacke") or []
    podl = f'<ol class="tacke">{"".join(tekst_tacke(p) for p in pod)}</ol>' if pod else ""
    return f'<li id="{e(sidro(t["id"]))}" data-id="{e(t["id"])}">{_prelomi(t["tekst"])}{podl}</li>' if t.get("id") else f"<li>{_prelomi(t['tekst'])}{podl}</li>"


def clanovi_od(k, cl: dict, a: dict, gl: list[dict]) -> dict[str, list[str]]:
    akt_od = gl[-1]["stupanje_na_snagu"] if gl and gl[-1]["broj"] == a["verzija"] else None
    out: dict[str, list[str]] = defaultdict(list)
    for c in cl["clanovi"]:
        vs = k.verzije.get(c["stavovi"][0]["id"]) if c["stavovi"] else None
        if vs and len(vs) == 1 and vs[0]["vazi_od"] and vs[0]["vazi_od"] != akt_od:
            out[vs[0]["vazi_od"]].append(c["id"].split("/", 1)[1])
    return dict(sorted(out.items()))


def strana_akta(k: Korpus, akt_id: str) -> str:
    a = k.akti[akt_id]
    cl = k.clanovi(akt_id)
    gl = k.glasnici[akt_id]
    sadrzaj, tok = [], []
    tren = {"deo": None, "glava": None, "odeljak": None, "pododeljak": None}
    samostalni_naslov = None
    nivoi = [("deo", "h2"), ("glava", "h2"), ("odeljak", "h3"), ("pododeljak", "h3")]
    for c in cl["clanovi"]:
        if "samostalni_clan" in c:
            sc = c["samostalni_clan"]
            n = f"{sc.get('naslov', 'Zakon o izmenama')} („Sl. glasnik RS“, br. {', '.join(sc.get('sluzbeni_glasnik', []))}): samostalni članovi"
            if n != samostalni_naslov:
                samostalni_naslov = n
                sid = "sam-" + re.sub(r"[^0-9a-z]+", "-", ", ".join(sc.get("sluzbeni_glasnik", [])).lower()).strip("-")
                sadrzaj.append(f'<h2 class="odeljak" id="{sid}">{e(n)}</h2>')
                tok.append((0, sid, n))
        else:
            for i, (nivo, h) in enumerate(nivoi):
                v = c.get(nivo)
                if v and v != tren[nivo]:
                    for nize, _ in nivoi[i + 1:]:
                        tren[nize] = None
                    tren[nivo] = v
                    sid = f"{nivo}-{c['id'].split('/')[-1]}"
                    sadrzaj.append(f'<{h} class="odeljak {nivo}" id="{sid}">{e(v)}</{h}>')
                    tok.append((i, sid, v))
        cid = c["id"]
        ids = {cid}
        stavovi = []
        for s in c["stavovi"]:
            ids.add(s["id"])
            for t in s.get("tacke", []):
                if isinstance(t, dict) and t.get("id"):
                    ids.add(t["id"])
            broj = s["id"].rsplit("st-", 1)[-1] if "/st-" in s["id"] else ""
            br_html = (f'<a class="br" href="#{e(sidro(s["id"]))}" aria-label="Stav {e(broj)}: stalan link">({e(broj)})</a>'
                       if len(c["stavovi"]) > 1 else f'<a class="br" href="#{e(sidro(s["id"]))}" aria-label="Stalan link na stav">¶</a>')
            tacke = f'<ol class="tacke">{"".join(tekst_tacke(t) for t in s["tacke"])}</ol>' if s.get("tacke") else ""
            # Naziv akta i glasnik su jednom na #tekst-akta; stav nosi samo svoj deo id-a i oznake
            # (app.js ih sklapa), jer akt sa desetinama hiljada stavova inače prelazi 25 MiB (Pages).
            # Samo stav ima relativan data-id: njega čita app.js (alatkeStava); član i tačka
            # zadržavaju pun id kao oznaku za čitaoca HTML-a, a nijedan kod ga ne koristi.
            c_attr = f' data-c="{e(oznaka_stava(k, s["id"]))}"' if s["id"] in k.odredbe else ""
            stavovi.append(
                f'<div class="stav" id="{e(sidro(s["id"]))}" data-id="{e(s["id"].split("/", 1)[1])}"{c_attr}>{br_html}'
                f'<div class="tekst">{pasusi(s["tekst"])}{tacke}{pasusi(s.get("nastavak"))}</div></div>')
        naslov = c.get("naslov") or (c.get("samostalni_clan") or {}).get("naslov_clana")
        # u naslovu člana samo Lean nalazi, jedna značka po statusu; svi su u „Veze“
        po_statusu: dict[str, str] = {}
        for n in sorted(k.nalazi_clana.get(cid, ())):
            if k.nalazi[n]["izvor"] == "lean":
                po_statusu.setdefault(k.nalazi[n]["status"], n)
        zn = "".join(f' <a class="znacka-link" href="/nalazi/#{e(n)}">{znacka(s)}</a>' for s, n in po_statusu.items())
        sadrzaj.append(f"""<article class="clan" id="{e(sidro(cid))}" data-id="{e(cid)}">
<h3><a href="#{e(sidro(cid))}">{e(bez_clanova.naziv_jedinice(c))}</a>{f' <span class="naslov">{e(naslov)}</span>' if naslov else ''}{zn}</h3>
{''.join(stavovi)}
{veze_clana(k, cid, ids)}
</article>""")

    # potpis i prilozi (tabele, spiskovi, obrasci) nisu odredbe sa brojem, ali su deo teksta akta
    if cl.get("prilozi"):
        redovi = "\n".join(e(x) for p in cl["prilozi"] for x in p["tekst"])
        sadrzaj.append(f'<section class="prilozi" id="prilozi"><details><summary>Potpis i prilozi</summary>'
                       f'<div class="tekst-priloga">{redovi}</div></details></section>')
        tok.append((0, "prilozi", "Potpis i prilozi"))

    toc = "".join(f'<li class="nivo-{n}"><a href="#{e(sid)}">{e(t)}</a></li>' for n, sid, t in tok)
    objave = "".join(
        f"<li><b>{e(g['broj'])}</b> {e(g['opis'] or '')}"
        f"{' · objavljen ' + e(datum_sr(g['datum_objave'])) if g['datum_objave'] else ''}"
        f"{' · na snazi od ' + e(datum_sr(g['stupanje_na_snagu'])) if g['stupanje_na_snagu'] else ''}"
        f"{'<br><span class=\"sivo mali\">Odložena primena: ' + e(g['primena_napomena']) + '</span>' if g['primena_napomena'] else ''}</li>"
        for g in gl)
    ist = istorija.ucitaj(ROOT / a["putanja"])
    podaci = {
        "akt": akt_id, "naziv": a["naziv"], "verzija": a["verzija"], "preuzeto": a["preuzeto"],
        "glasnici": [{k2: g[k2] for k2 in ("broj", "datum_objave", "stupanje_na_snagu", "primena_napomena")} for g in gl],
        # verzije akta od početka praćenja glasnika (preuzeta = false: tekst te verzije nemamo)
        "istorija": [{"verzija": v["verzija"], "vazi_od": v["vazi_od"], "vazi_do": v["vazi_do"],
                      "preuzeta": v.get("preuzeta", True)} for v in ist["verzije"]] if ist else [],
        # od kada najkasnije važi današnji tekst člana, kad je to drugi dan nego za akt: datum → članovi
        "clanovi_od": clanovi_od(k, cl, a, gl),
        # stavovi sa ranijim tekstom ili dodati od početka praćenja (tačan dan nastanka)
        "verzije": {i: [{x: v[x] for x in ("verzija", "vazi_od", "vazi_od_tacno", "vazi_do", "tekst")} for v in vs]
                    for i, vs in k.verzije_akta.get(akt_id, {}).items()},
    }
    eli = f'<span class="eli" title="European Legislation Identifier">ELI <code>{e(a["eli"])}</code></span>' if a["eli"] else ""
    pis = f'<a href="{e(a["pis_url"] or a["izvor_url"])}" rel="noopener">Akt u PIS-u</a>'
    hijerarhija = osnov_akta(k, akt_id)
    telo = f"""
<nav class="putanja mali" aria-label="Putanja"><a href="/propisi/">Propisi</a> › {e(VRSTE_AKATA.get(a['vrsta'], a['vrsta']))}</nav>
<h1 class="serif">{e(a['naziv'])}</h1>
<p class="meta-akta">{e(glasnik_oznaka(gl))} <span class="znacka {'zeleno' if a['status'] == 'važeći' else 'sivo'}">{e((a['status'] or '').capitalize())}</span>
<span>{e(a['vrsta_teksta'] or 'tekst')} zaključno sa {e(a['verzija'])}</span> {pis} {eli}</p>
{hijerarhija}<div class="alati-akta red">
<label class="red">Tekst na dan <input type="date" id="datum" data-akt="{e(akt_id)}"></label>
<details class="istorija"><summary class="dugme">Istorija objavljivanja</summary><ul>{objave}</ul></details>
</div>
<div id="vazenje" class="obavestenje" hidden></div>
<div class="akt-raspored">
<nav class="sadrzaj-akta" aria-label="Sadržaj akta"><details><summary>Sadržaj</summary><ol>{toc}</ol></details></nav>
<div class="tekst-akta" id="tekst-akta" data-akt="{e(akt_id)}" data-naziv="{e(a['naziv'])}" data-glasnik="{e(glasnik_oznaka(gl))}">
{''.join(sadrzaj)}
</div>
</div>
<script type="application/json" id="podaci-akta">{json.dumps(podaci, ensure_ascii=False).replace('</', '<\\/')}</script>
"""
    return strana(k, a["naziv"], telo, "propisi", opis=f"{a['naziv']}, {glasnik_oznaka(gl)}: tekst po članovima.",
                  putanja=f"/propisi/{akt_id}/")


def osnov_akta(k: Korpus, akt_id: str) -> str:
    """Hijerarhija oko akta: na osnovu čega je podzakonski akt donet (sa linkom na član zakona)
    i koji su podzakonski akti iz korpusa doneti na osnovu ovog akta."""
    delovi = []
    stavke = []
    for o in k.osnov.get(akt_id, []):
        if o["osnov_akt"] in k.akti:
            v = k.akti[o["osnov_akt"]]
            clanovi = [c.strip() for c in (o["clanovi"] or "").split(",") if c.strip()]
            linkovi = ", ".join(
                f'<a href="{e(url_odredbe(v["id"] + "/cl-" + c))}">{e(c)}</a>'
                if f'{v["id"]}/cl-{c}' in k.odredbe else e(c) for c in clanovi)
            stavke.append(f'<li><a href="/propisi/{e(v["id"])}/">{e(v["naziv"])}</a>'
                          f'{" – čl. " + linkovi if linkovi else ""}</li>')
        elif o["naziv"]:
            stavke.append(f'<li>{e(o["naziv"])} <span class="sivo">(van korpusa)</span></li>')
    if stavke:
        delovi.append(f'<details class="hijerarhija" open><summary>Doneto na osnovu</summary><ul>{"".join(stavke)}</ul></details>')
    izvedeni = sorted((i for i in sorted(set(k.na_osnovu.get(akt_id, []))) if i in k.akti),
                      key=lambda i: (k.akti[i]["polozaj"], k.akti[i]["naziv"]))
    if izvedeni:
        lista = "".join(f'<li><a href="/propisi/{e(i)}/">{e(k.akti[i]["naziv"])}</a></li>' for i in izvedeni)
        delovi.append(f'<details class="hijerarhija"><summary>Podzakonski akti doneti na osnovu ovog akta '
                      f'({len(izvedeni)})</summary><ul>{lista}</ul></details>')
    return "".join(delovi)


def odredbe_ocene(k: Korpus, o: dict) -> str:
    """Odredbe na koje se ocena poziva: iz korpusa sa linkom, ostale kao tekst."""
    stavke = []
    for i in o.get("odredbe", []):
        od = k.odredbe.get(i)
        tekst = oznaka(k.akti[od["akt_id"]], od) if od else i
        stavke.append(f'<li><a href="{e(url_odredbe(i))}">{e(tekst)}</a></li>')
    stavke += [f"<li>{e(s)} <span class=\"sivo\">(van korpusa)</span></li>" for s in o.get("spoljne_odredbe", [])]
    return f'<div class="mali">Poziva se na:<ul>{"".join(stavke)}</ul></div>' if stavke else ""


def strana_nalazi(k: Korpus) -> str:
    po_nalazu: dict[str, list[dict]] = defaultdict(list)
    for no in k.nalazi_odredbe:
        po_nalazu[no["nalaz_id"]].append(no)

    def kartica(n: dict) -> str:
        citati = []
        for no in sorted(po_nalazu[n["id"]], key=lambda x: list(ULOGE).index(x["uloga"]) if x["uloga"] in ULOGE else 9):
            o = k.odredbe.get(no["odredba_id"])
            if not o:
                citati.append(f'<blockquote class="citat"><p>{e(no["odredba_id"])} (nije u korpusu)</p></blockquote>')
                continue
            akt = k.akti[o["akt_id"]]
            aktuelno = "" if no["tekst_hash_aktuelan"] in (1, None) else '<span class="znacka crveno">tekst se promenio</span>'
            citati.append(f"""<blockquote class="citat">
<div class="uloga">{e(ULOGE.get(no['uloga'], no['uloga']))}</div>
<a href="{e(url_odredbe(o['id']))}"><b>{e(oznaka(akt, o))}</b></a>
<p class="serif">{e(o['tekst'])}</p>
<div class="mali sivo">Verzija {e(no['verzija'] or akt['verzija'])} · <a href="{e(akt['pis_url'] or akt['izvor_url'])}" rel="noopener">PIS</a>{' · ELI <code>' + e(akt['eli']) + '</code>' if akt['eli'] else ''} {aktuelno}</div>
</blockquote>""")
        dokaz = ""
        if n["dokaz"]:
            dokaz = (f'<div class="dokaz"><span>Lean dokaz</span><code>{e(n["dokaz"])}</code>'
                     f'<a href="{e(n["dokaz_url"] or GITHUB)}">Izvor</a></div>')
        elif n["dokaz_url"]:
            dokaz = f'<p class="mali sivo">Pronađeno alatom: <a href="{e(n["dokaz_url"])}">{e(n["dokaz_url"].rsplit("/", 1)[-1])}</a></p>'
        tema = f' · {e(n["tema"].replace("nadleznost", "nadležnost"))}' if n["tema"] else ""
        ocene = k.ocene.get(n["id"], [])
        nova = (f'{GITHUB}/issues/new?template=strucna-ocena.yml&nalaz={n["id"]}'
                f'&title=Stru%C4%8Dna+ocena%3A+{n["id"]}')
        stavke = "".join(f"""<li class="ocena">
<div class="red">{znacka(o['ocena'])}<b>{e(o['autor']['ime'])}</b><span class="sivo mali">{e(o['autor']['zvanje'])} · {e(o['autor']['kredencijal'])}</span>
{f'<a class="mali" href="{e(o["autor"]["provera_url"])}" rel="noopener nofollow">provera</a>' if o['autor'].get('provera_url') else ''}</div>
<p class="obrazlozenje">{e(o['obrazlozenje'])}</p>
{odredbe_ocene(k, o)}
<p class="mali sivo">Sukob interesa: {e(o['sukob_interesa'])} · {e(datum_sr(o['datum']))} · <a href="{e(o['izvor'] or GITHUB)}">izvor</a> · CC BY 4.0</p>
</li>""" for o in ocene)
        dugme = (f'<p><a class="dugme malo" href="{e(nova)}" rel="noopener">Dodaj stručnu ocenu</a> '
                 f'<a class="mali" href="{GITHUB}/blob/main/docs/strucne-ocene.md">Uputstvo</a></p>'
                 if n["izvor"] in ("lean", "llm") else "")
        ocene_html = "" if not ocene and not dugme else (f'<details class="ocene"><summary>Stručne ocene ({len(ocene)})</summary>'
                      f'<p class="mali sivo">Lično mišljenje autora sa proverenim kredencijalom; ne menja status nalaza i nije pravni savet.</p>'
                      f'<ul>{stavke}</ul>{dugme}</details>')
        opis = n["opis"]
        return f"""<article class="kartica nalaz" id="{e(n['id'])}">
<div class="red">{znacka(n['status'])}<span class="mali sivo">{e(n['vrsta'])}{tema}</span></div>
<h3><a href="#{e(n['id'])}">{e(n['id'])}</a></h3>
<p>{e(opis)}</p>
<div class="citati">{''.join(citati)}</div>
{dokaz}
{ocene_html}
</article>"""

    lean = [n for n in k.nalazi.values() if n["izvor"] == "lean"]
    ostali = [n for n in k.nalazi.values() if n["izvor"] != "lean"]
    kolizije = sorted((n for n in ostali if n["status"] == "llmKolizija"),
                      key=lambda n: (naziv_oblasti(n["oblast"] or "ostalo"), n["id"]))
    po_oblasti: dict[str, list[dict]] = defaultdict(list)
    for n in ostali:
        po_oblasti[n["oblast"] or "ostalo"].append(n)
    red_statusa = ["llmKolizija", "llmZastarela", "kandidat", "llmRazlika"]

    def sortiraj(lst: list[dict]) -> list[dict]:
        return sorted(lst, key=lambda n: (red_statusa.index(n["status"]) if n["status"] in red_statusa else 9, n["id"]))

    def brojevi(lst: list[dict]) -> str:
        c = defaultdict(int)
        for n in lst:
            c[n["status"]] += 1
        return " ".join(f'{znacka(st)} {c[st]}' for st in red_statusa if c[st])

    bez_ocene = int(k.meta.get("ocene_llm_bez_ocene") or 0)
    ocenjeno = int(k.meta.get("ocene_llm_ocenjeno") or 0)
    datum_ocene = k.meta.get("ocene_llm_azurirano")
    poslednja = f"Poslednja LLM ocena: {e(datum_sr(datum_ocene))}" if datum_ocene else "LLM ocena još nije rađena."
    if bez_ocene:
        stanje_ocene = (f'<div class="obavestenje upozorenje"><p><span class="znacka zuto">LLM ocena zaostaje</span> '
                        f'{bez_ocene} od {bez_ocene + ocenjeno} kandidata još nije ocenjeno; '
                        f'do ocene su prikazani kao heuristički kandidati. {poslednja}</p></div>')
    else:
        stanje_ocene = f'<p class="mali sivo">{poslednja} Ocenjeni su svi kandidati ({ocenjeno}).</p>'
    uvod = f"""<p class="sivo">Kolizije se traže među matičnim zakonima i Ustavom, i između podzakonskih akata i zakona na osnovu kojih su doneti,
posle svake izmene korpusa: pretraga predlaže parove sličnih odredbi sa različitim rokom, pragom, iznosom, modalnošću ili nadležnim organom,
jezički model ih ocenjuje, a Lean potvrđuje ili opovrgava gde je moguće.
Van pretrage su zakoni o potvrđivanju međunarodnih ugovora, budžeti i pojedinačni finansijski zakoni (krediti, garancije) i kaznene odredbe;
podzakonski akti se još ne porede međusobno ni sa zakonima koji im nisu osnov. „Noviji“ akt znači noviji broj Sl. glasnika za ceo akt, ne za pojedinačnu odredbu.
Nalaz je činjenica o tekstu, ne pravno mišljenje.</p>
{stanje_ocene}
<ul class="mali sivo">{''.join(f'<li><b>{e(naziv)}</b>: {e(IZVORI_NALAZA[izv])}</li>' for izv, naziv in
    (("lean", "Lean"), ("llm", "LLM ocena"), ("heuristika", "Heuristički kandidat")))}</ul>"""
    redovi = "".join(
        f'<tr><td><a href="/nalazi/{e(o)}/">{e(naziv_oblasti(o))}</a></td><td>{len(lst)}</td><td>{brojevi(lst)}</td></tr>'
        for o, lst in sorted(po_oblasti.items(), key=lambda x: naziv_oblasti(x[0])))
    telo = f"""<h1>Nalazi usklađenosti</h1>
{uvod}
<h2 id="kolizije">Verovatne kolizije ({len(kolizije)})</h2>
<p class="sivo">Odredbe koje se ne mogu istovremeno primeniti na isti slučaj, po oceni jezičkog modela. Uz svaku su obe odredbe
sa članom i stavom, verzija akta i pravilo koje koliziju rešava. Podzakonski akt mora biti saglasan zakonu (čl. 195 Ustava),
pa prednost ima zakon.</p>
{''.join(kartica(n) for n in kolizije) or '<p>Trenutno nema nijedne.</p>'}
<h2 id="lean">Potvrđeno u Lean-u ({len(lean)})</h2>
{''.join(kartica(n) for n in lean)}
<h2 id="oblasti">Kandidati po oblastima ({len(ostali)})</h2>
<div class="tabela"><table><thead><tr><th>Oblast</th><th>Nalaza</th><th>Status</th></tr></thead><tbody>{redovi}</tbody></table></div>"""
    strane = {"nalazi/index.html": strana(k, "Nalazi", telo, "nalazi", putanja="/nalazi/")}
    for o, lst in po_oblasti.items():
        t = f"""<p class="mali"><a href="/nalazi/">← Svi nalazi</a></p>
<h1>Nalazi: {e(naziv_oblasti(o))} ({len(lst)})</h1>
{uvod}
<p>{brojevi(lst)}</p>
{''.join(kartica(n) for n in sortiraj(lst))}"""
        strane[f"nalazi/{o}/index.html"] = strana(k, f"Nalazi: {naziv_oblasti(o)}", t, "nalazi", putanja=f"/nalazi/{o}/")
    return strane


def naziv_oblasti(slug: str) -> str:
    """Naziv oblasti iz PIS klasifikacije (kolizije/kandidati-*.json), ne iz sluga direktorijuma."""
    if not hasattr(naziv_oblasti, "nazivi"):
        naziv_oblasti.nazivi = {"izbori": "Izbori"}
        for ime in ("kandidati-podzakonski.json", "kandidati-korpus.json"):
            p = ROOT / "kolizije" / ime
            if p.exists():
                naziv_oblasti.nazivi.update(json.loads(p.read_text(encoding="utf-8")).get("nazivi_oblasti", {}))
    return naziv_oblasti.nazivi.get(slug) or slug.replace("-", " ").capitalize()


def strana_novo(k: Korpus, nedelje: list[dict]) -> str:
    delovi = []
    for n in nedelje:
        st = "".join(
            f'<li><span class="sivo mali">{e(datum_sr(d["datum"]))}</span><br><a href="{e(d["link"])}"><b>{e(d["naslov"])}</b></a><br>{e(d["opis"])}</li>'
            for d in n["dogadjaji"])
        delovi.append(f'<section class="kartica" id="{n["id"]}"><h2>Nedelja {e(opseg(n))}</h2><ul class="lista">{st}</ul></section>')
    telo = f"""<div class="red razmak"><h1>Šta je novo</h1><a class="dugme" href="/novo/rss.xml">{ikona('rss', 16)} RSS</a></div>
<p class="sivo">Nedeljni pregled: obrađeni brojevi „Službenog glasnika RS“, novi akti u korpusu i novi nalazi. Datum je dan obrade u bazi.</p>
{''.join(delovi) or '<p>Još nema događaja.</p>'}"""
    return strana(k, "Šta je novo", telo, "novo", putanja="/novo/")


def rss(nedelje: list[dict]) -> str:
    stavke = []
    for n in nedelje[:30]:
        poslednji = max(d["datum"] for d in n["dogadjaji"])
        vreme = dt.datetime.fromisoformat(poslednji).replace(hour=12, tzinfo=dt.timezone.utc)
        opis = "<ul>" + "".join(f'<li><a href="{e(ADRESA + d["link"])}">{e(d["naslov"])}</a>: {e(d["opis"])}</li>' for d in n["dogadjaji"]) + "</ul>"
        stavke.append(f"""<item>
<title>{e(f'Šta je novo: {opseg(n)}')}</title>
<link>{e(f'{ADRESA}/novo/#{n["id"]}')}</link>
<guid isPermaLink="false">{e(f'{ADRESA}/novo/{n["id"]}/{len(n["dogadjaji"])}')}</guid>
<pubDate>{format_datetime(vreme)}</pubDate>
<description>{e(opis)}</description>
</item>""")
    return f"""<?xml version="1.0" encoding="utf-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
<title>{e(NAZIV)}: Šta je novo</title>
<link>{e(ADRESA)}/novo/</link>
<atom:link href="{e(ADRESA)}/novo/rss.xml" rel="self" type="application/rss+xml"/>
<description>Nedeljni pregled obrađenih brojeva „Službenog glasnika RS“ i novih nalaza.</description>
<language>sr-Latn</language>
{''.join(stavke)}
</channel>
</rss>
"""


def rec_akt(n: int) -> str:
    """Srpska množina: 1 akt, 2–4 akta, 5–20 akata (21 akt, 32 akta, 111–114 akata)."""
    if n % 100 in (11, 12, 13, 14):
        return "akata"
    return {1: "akt", 2: "akta", 3: "akta", 4: "akta"}.get(n % 10, "akata")


def strana_stanje(k: Korpus) -> str:
    akti = sorted(k.akti.values(), key=lambda a: (a["naziv"] or "").casefold())
    redovi = "".join(
        f'<tr><td><a href="/propisi/{e(a["id"])}/">{e(a["naziv"])}</a></td><td>{e(a["verzija"])}</td>'
        f'<td>{e(datum_sr(a["preuzeto"]))}</td><td><a href="{e(a["pis_url"] or a["izvor_url"])}" rel="noopener">PIS</a></td></tr>'
        for a in akti)
    m = k.meta
    telo = f"""<h1>Stanje baze</h1>
<p>Baza ažurirana {e(datum_sr(m.get('azurirano')))}; {azurnost_glasnika(m)} Izgrađeno iz commit-a <code>{e((m.get('git_commit') or '?')[:10])}</code>.
Isto stanje je i mašinski čitljivo: <a href="/stanje.json">stanje.json</a>.</p>
<p>Za svaki akt: do kog broja Službenog glasnika je tekst prečišćen, kada je preuzet i veza na izvor.</p>
<label class="polje-filtera" for="filter-akata">Pronađi akt
<input id="filter-akata" type="search" placeholder="npr. izbor narodnih poslanika" autocomplete="off"></label>
<p class="mali sivo">Prikazano akata: <span id="broj-akata">{len(akti)}</span> od {len(akti)}</p>
<div class="tabela"><table id="tabela-stanja"><thead><tr><th>Akt</th><th>Tekst zaključno sa</th><th>Preuzeto</th><th>Izvor</th></tr></thead><tbody>{redovi}</tbody></table></div>"""
    return strana(k, "Stanje baze", telo, "o", opis="Do kog broja Službenog glasnika je ažuran svaki propis u bazi.", putanja="/stanje/")


def strana_o_projektu(k: Korpus) -> str:
    telo = f"""<h1>O sajtu</h1>
<nav class="sadrzaj-strane" aria-label="Sadržaj strane"><ul>
<li><a href="#sta-je">Šta je {e(NAZIV)}</a></li>
<li><a href="#prednosti">Po čemu se razlikuje</a></li>
<li><a href="#kako">Kako ga najbolje koristiti</a></li>
<li><a href="#stanje">Stanje baze</a></li>
<li><a href="#citiranje">Citiranje i linkovi</a></li>
<li><a href="/mcp/">Uputstvo za MCP server i API</a></li>
<li><a href="/provera-predloga/">Provera predloga zakona (Lean 4)</a></li>
</ul></nav>
<h2 id="sta-je">Šta je {e(NAZIV)}</h2>
<p>{e(NAZIV)} je otvoren, nekomercijalan projekat za sistematizaciju propisa Republike Srbije. Propisi su razloženi na član, stav
i tačku, svaka odredba ima stalnu adresu i zna iz kog broja „Službenog glasnika RS“ potiče. Pojedine odredbe su formalizovane
u Lean 4, pa se usklađenost propisa proverava mašinski, a ne samo čitanjem.</p>
<p>Sajt prikazuje tekst, citate, verzije i nalaze. Ne tumači propise i ne daje pravne savete.</p>
<p><strong>Ovo nije pravni savet.</strong> Sadržaj može biti nepotpun, zastareo ili pogrešan. Merodavan je samo tekst objavljen
u „Službenom glasniku Republike Srbije“.</p>

<h2 id="prednosti">Po čemu se razlikuje</h2>
<ul>
<li><strong>Pretraga po smislu, ne samo po rečima.</strong> Pitajte svojim rečima („koliko potpisa treba za kandidaturu“), na ćirilici
ili latinici, sa ili bez kvačica. Rezultat je stav, ne ceo zakon.</li>
<li><strong>Stalan link na svaki član, stav i tačku</strong>, pogodan za podneske, mejlove i beleške. Dugme „Kopiraj citat“ daje
oznaku odredbe sa brojevima Službenog glasnika.</li>
<li><strong>Tekst na dan i poređenje verzija.</strong> Vidite koji je tekst važio na određeni datum i šta se tačno promenilo
između dve verzije, reč po reč.</li>
<li><strong>Upućivanja u oba smera.</strong> Uz svaki član su odredbe na koje upućuje i odredbe koje upućuju na njega.</li>
<li><strong>Nalazi usklađenosti.</strong> Kolizije i praznine između propisa, sa citatima obe strane i, gde postoji, Lean dokazom
koji svako može ponovo da proveri. Stručnjaci mogu da ostave potpisanu ocenu nalaza.</li>
<li><strong>Jasno stanje ažurnosti.</strong> Na vrhu svake strane piše kada je baza ažurirana i koji je poslednji obrađeni broj
Službenog glasnika, a „Šta je novo“ (i RSS) prati izmene nedeljno.</li>
<li><strong>Otvoreni podaci.</strong> Korpus, alati i dokazi su javni na <a href="{GITHUB}">GitHub-u</a>; isti podaci su dostupni
AI asistentima preko <a href="/mcp/">MCP servera</a>.</li>
</ul>

<h2 id="kako">Kako ga najbolje koristiti</h2>
<ol>
<li><strong>Počnite od pitanja.</strong> Na strani <a href="/">Pretraga</a> opišite situaciju u jednoj rečenici. Ako tražite tačan
izraz, izaberite pretragu po rečima. Za poznatu odredbu je najbrže <a href="/propisi/">Propisi</a> → akt → član.</li>
<li><strong>Proverite datum.</strong> Ako vas zanima stanje u prošlosti (npr. dan raspisivanja izbora), uz propis izaberite
„Tekst na dan“. Odredbe koje tada nisu važile su označene.</li>
<li><strong>Pratite veze.</strong> Otvorite „Veze“ ispod člana da vidite na šta upućuje i šta upućuje na njega; definicije pojmova
su često u drugom članu.</li>
<li><strong>Pogledajte nalaze.</strong> Značka uz odredbu znači da postoji nalaz usklađenosti. Na strani <a href="/nalazi/">Nalazi</a>
su citati, obrazloženje i dokaz.</li>
<li><strong>Citirajte tačno.</strong> „Kopiraj citat“ ili „Kopiraj link“ uz stav; link vodi tačno na taj stav.</li>
<li><strong>Uvek proverite izvor.</strong> Uz svaki propis je veza na Pravno-informacioni sistem (PIS) i ELI identifikator.</li>
<li><strong>Pratite izmene.</strong> Pretplatite se na <a href="/novo/rss.xml">RSS</a> strane <a href="/novo/">Šta je novo</a>.</li>
</ol>

<h2 id="stanje">Stanje baze</h2>
<p>Baza ažurirana {e(datum_sr(k.meta.get('azurirano')))}; {azurnost_glasnika(k.meta)}
U bazi je {len(k.akti)} {rec_akt(len(k.akti))}. Stanje za svaki akt je na strani
<a href="/stanje/">Stanje baze</a>.</p>
<h2 id="citiranje">Citiranje i linkovi</h2>
<p>Svaki član, stav i tačka imaju stalan link, npr. <code>/propisi/zinp/#cl-60-st-2</code>, isti kao identifikator u korpusu
(<code>zinp/cl-60/st-2</code>). Dugme „Kopiraj citat“ daje oznaku odredbe sa brojevima Službenog glasnika.</p>
<h2>Za predlagače zakona, programere i AI asistente</h2>
<p>Isti podaci su dostupni preko MCP servera i JSON API-ja: <a href="/mcp/">uputstvo za MCP server i API</a>. Predlagači zakona
mogu lokalno da provere nacrt propisa protiv naše Lean biblioteke: <a href="/provera-predloga/">provera predloga zakona</a>.
Izvorni kod, korpus i Lean dokazi su na <a href="{GITHUB}">GitHub-u</a>.</p>"""
    return strana(k, "O sajtu", telo, "o", opis=f"Šta je {NAZIV}, po čemu se razlikuje i kako ga najbolje koristiti.",
                  putanja="/o-projektu/")


MCP_ALATI = [
    ("pretrazi", "Pretraga po smislu i po rečima; vraća ceo tekst najboljih stavova, citat i važenje akta.",
     "Koliko potpisa birača treba za proglašenje izborne liste?"),
    ("procitaj_odredbu", "Tekst člana, stava ili tačke sa citatom i važenjem na datum.", "Pročitaj član 60 stav 2 ZINP."),
    ("vazi_li", "Da li akt i tekst iz korpusa važe na datum, sa izvorima datuma.", "Da li je ta odredba važila 1. 3. 2024?"),
    ("istorija", "Objavljivanja u Sl. glasniku, stupanje na snagu i verzije odredbe.", "Kada je menjan Zakon o izboru narodnih poslanika?"),
    ("upucivanja", "Odlazna i dolazna upućivanja odredbe.", "Koje odredbe upućuju na član 60?"),
    ("pojmovnik", "Gde je pojam definisan ili uveden skraćenicom („u daljem tekstu“).", "Šta se smatra „izbornom listom“?"),
    ("kolizije", "Nalazi usklađenosti za ceo korpus (Lean, LLM ocene i heuristički kandidati).", "Ima li kolizija u propisima o radnim odnosima?"),
    ("proveri_formalno", "Lean formalizacija odredbe i da li je dokaz vezan za aktuelni tekst.", "Da li je rok iz člana 60 ZINP formalizovan?"),
    ("stanje_baze", "Do kog datuma i do kog broja Sl. glasnika je baza ažurna.", "Koliko je baza ažurna?"),
    ("akti", "Spisak propisa u korpusu sa glasnicima.", "Koji su propisi u bazi?"),
]


def strana_mcp(k: Korpus) -> str:
    adresa = e(MCP_ADRESA)
    alati = "".join(f"<tr><td><code>{e(a)}</code></td><td>{e(o)}</td><td>{e(p)}</td></tr>" for a, o, p in MCP_ALATI)
    telo = f"""<h1>Uputstvo za MCP server i API</h1>
<p>MCP (Model Context Protocol) je otvoren standard kojim AI asistenti (Claude, ChatGPT, Cursor, VS Code i drugi) koriste
spoljne izvore podataka. Kada povežete {e(NAZIV)} MCP server, asistent na pitanja o propisima odgovara iz ovog korpusa:
navodi tačan član, stav i tačku, broj Službenog glasnika, PIS vezu i ELI, umesto da odgovara iz sećanja.</p>
<p>U našem merenju (24 pitanja o izbornim propisima) asistent je sa MCP serverom tačno odgovorio na 24, a bez njega na 14.</p>

<h2 id="povezivanje">1. Povežite asistenta</h2>
<p>Adresa servera (Streamable HTTP): <code>{adresa}</code>. Server je javan i radi bez prijave.</p>
<h3>Claude (claude.ai, Claude Desktop, mobilna aplikacija)</h3>
<p>Settings → Connectors → Add custom connector, upišite ime (npr. {e(NAZIV)}) i gornju adresu, pa sačuvajte. Konektor zatim
uključite u razgovoru (dugme „+“ → Connectors).</p>
<h3>Claude Code</h3>
<pre><code>claude mcp add --transport http serbianlaw {adresa}</code></pre>
<h3>Cursor, VS Code i drugi klijenti</h3>
<p>U podešavanjima MCP servera dodajte server tipa HTTP (Streamable HTTP) sa gornjom adresom. Klijenti koji podržavaju samo
lokalne (stdio) servere mogu da koriste most <code>mcp-remote</code>:</p>
<pre><code>{{
  "mcpServers": {{
    "serbianlaw": {{ "command": "npx", "args": ["-y", "mcp-remote", "{adresa}"] }}
  }}
}}</code></pre>

<h2 id="kljuc">2. Ograničenja i lični ključ</h2>
<p>Bez ključa važi 20 zahteva u minuti po IP adresi i zajednički dnevni plafon za sve anonimne korisnike. Za veći obim
(aplikacije, istraživanje) zatražite lični API ključ otvaranjem
<a href="{GITHUB}/issues/new?title=Zahtev+za+MCP+klju%C4%8D" rel="noopener">zahteva na GitHub-u</a>, uz opis namene. Ključ se
šalje privatno, nikada u javnom komentaru, i daje 60 zahteva u minuti i sopstvenu dnevnu kvotu. Šalje se u zaglavlju
<code>Authorization: Bearer slk_…</code>, npr. u Claude Code-u dodavanjem
<code>--header "Authorization: Bearer slk_VAŠ_KLJUČ"</code>.</p>

<h2 id="koriscenje">3. Kako pitati</h2>
<ul>
<li>Pitajte prirodno, na srpskom, ćirilicom ili latinicom. Asistent sam bira alat.</li>
<li>Tražite citate: „odgovori sa citatom člana i stava i brojem Službenog glasnika“.</li>
<li>Ako je bitan datum, navedite ga: „po tekstu koji je važio 15. 3. 2024“.</li>
<li>Proverite citirane odredbe klikom na link ka ovom sajtu ili PIS-u. Server daje činjenice i citate, a tumačenje je odgovornost asistenta i vaša.</li>
</ul>
<div class="tabela"><table class="alati"><thead><tr><th>Alat</th><th>Šta radi</th><th>Primer pitanja</th></tr></thead><tbody>{alati}</tbody></table></div>

<h2 id="api">JSON API</h2>
<p>Isti podaci su dostupni i kao JSON API (<code>GET /api/v1/…</code> na istoj adresi, bez <code>/mcp</code>), uz ista ograničenja:
<code>stanje</code>, <code>akti</code>, <code>pretraga</code>, <code>odredba</code>, <code>vazi</code>, <code>istorija</code>,
<code>razlika</code>, <code>upucivanja</code>, <code>pojmovi</code>, <code>nalazi</code>, <code>formalno</code>. Parametri i
primeri su u <a href="{GITHUB}/blob/main/mcp/README.md" rel="noopener">dokumentaciji servera</a>.</p>
<p>Svaki odgovor nosi stanje baze (datum ažuriranja i poslednji broj Službenog glasnika), pa uvek znate koliko je odgovor ažuran.</p>"""
    return strana(k, "Uputstvo za MCP server", telo, "o", opis=f"Kako povezati AI asistenta sa {NAZIV} MCP serverom.",
                  putanja="/mcp/")


def strana_provera_predloga(k: Korpus) -> str:
    br_ref = len({r["odredba_id"] for r in k.lean})
    br_lean = sum(1 for n in k.nalazi.values() if n["izvor"] == "lean")
    telo = f"""<h1>Provera predloga zakona (Lean 4)</h1>
<p>Ako pišete predlog zakona, amandman ili podzakonski akt, njegovu tehničku usklađenost sa Ustavom i važećim zakonima iz
{e(NAZIV)} baze možete proveriti <strong>potpuno lokalno na svom računaru</strong> — tekst neobjavljenog nacrta nikad ne
napušta vaš računar.</p>

<h2 id="kako-radi">1. Kako funkcioniše</h2>
<ol>
<li><strong>Preuzmite šablon</strong> <a href="{GITHUB}/tree/main/sablon-predlog" rel="noopener"><code>sablon-predlog/</code></a>
sa GitHub-a i instalirajte Lean 4 (<a href="https://github.com/leanprover/elan" rel="noopener">elan</a>).</li>
<li>U vašem <code>lakefile.toml</code> biblioteka <code>SerbianLaw</code> se uvozi direktno kao zavisnost (bez spoljnih paketa,
kompajlira se za nekoliko sekundi):
<pre><code>[[require]]
name = "SerbianLaw"
git = "{GITHUB}"
subDir = "lean"
rev = "&lt;commit-ili-tag&gt;"  # fiksirana verzija iz sablon-predlog/lakefile.toml</code></pre></li>
<li>Povežite svog AI asistenta na javni <a href="/mcp/">MCP server</a> da brzo pronađe relevantne odredbe Ustava i važećih zakona
i njihove postojeće Lean definicije (<code>proveri_formalno</code>, <code>kolizije</code>, <code>upucivanja</code>).</li>
<li>Formalizujte numeričke i logičke odredbe predloga (rokove, pragove, uslove, raspodelu) u <code>Predlog.lean</code> i pokrenite:
<pre><code>lake build</code></pre>
Proverite izlaz <code>#print axioms</code> — dokaz je valjan samo ako ne sadrži <code>sorryAx</code> ni skrivene aksiome.</li>
</ol>
<p>Detaljno uputstvo sa primerom dokaza saglasnosti i kontraprimera je u
<a href="{GITHUB}/blob/main/docs/provera-predloga-lokalno.md" rel="noopener">dokumentaciji na GitHub-u</a>.</p>

<h2 id="sta-se-meri">2. Šta Lean proverava, a šta ne meri</h2>
<p>U bazi je trenutno formalizovano <strong>{br_ref}</strong> odredbi i potvrđeno <strong>{br_lean}</strong> formalnih nalaza
(<a href="/nalazi/#lean">svi Lean nalazi</a>).</p>
<ul>
<li><strong>Šta proverava Lean:</strong> da predloženi rokovi ne probijaju ustavne granice (kao u nalazu
<a href="/nalazi/#K-0005">K-0005</a>), da pragovi i formule nemaju matematičke anomalije (<a href="/nalazi/#K-0006">K-0006</a>)
ili pravne praznine (<a href="/nalazi/#K-0007">K-0007</a>). Postojanje i važenje citiranih odredbi proveravaju
<a href="/mcp/">MCP server</a> i skripta <code>alati/proveri_reference.py</code>.</li>
<li><strong>Formalizovanost nije mera „kvaliteta zakona“:</strong> dobar zakon namerno sadrži pravne standarde
(„opravdan razlog“, „savesnost i poštenje“, „razuman rok“) koje tumači sud. U tipičnom zakonu samo oko 5–10% stavova je
pogodno za formalizaciju; procenat formalizovanog teksta meri pokrivenost baze, a ne kvalitet propisa.</li>
<li><strong>Vernost prevoda:</strong> Lean dokazuje da je formalni model konzistentan, ali pravnik mora da proveri da li
napisani Lean kod zaista verno opisuje tekst predloga.</li>
</ul>"""
    return strana(k, "Provera predloga zakona", telo, "o",
                  opis=f"Kako lokalno proveriti predlog zakona u Lean 4 protiv {NAZIV} baze i MCP servera.",
                  putanja="/provera-predloga/")


def nalazi_indeks(k: Korpus) -> dict:
    """Mali indeks (odredba → nalazi) za značke uz rezultate pretrage."""
    nalazi = defaultdict(list)
    for no in k.nalazi_odredbe:
        nalazi[no["odredba_id"]].append({"id": no["nalaz_id"], "status": k.nalazi[no["nalaz_id"]]["status"]})
    return {"nalazi": nalazi, "statusi": {s: v[0] for s, v in STATUSI.items()}}


def pretraga_json(k: Korpus) -> dict:
    """Rezervna pretraga u pregledaču (kada API nije dostupan): tekst po stavu."""
    stavovi = []
    for o in k.odredbe.values():
        if o["nivo"] != "stav":
            continue
        stavovi.append({
            "id": o["id"], "akt": o["akt_id"], "clan": o["clan"], "stav": o["stav"], "naslov": o["naslov"],
            "tekst": o["tekst"], "oznaka": oznaka(k.akti[o["akt_id"]], o),
        })
    return {
        "akti": {a["id"]: {"naziv": a["naziv"], "verzija": a["verzija"], "pis_url": a["pis_url"] or a["izvor_url"], "eli": a["eli"]}
                 for a in k.akti.values()},
        "stavovi": stavovi,
    }


# --------------------------------------------------------------------------- glavno


def upisi(putanja: str, sadrzaj: str) -> None:
    p = DIST / putanja
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(sadrzaj, encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--bez-indeksa", action="store_true", help="koristi postojeći mcp/build/korpus.sqlite")
    args = ap.parse_args()
    if not args.bez_indeksa:
        subprocess.run([sys.executable, str(MCP / "skripte" / "izgradi_indeks.py")], check=True, stdout=subprocess.DEVNULL)
    k = Korpus(MCP / "build" / "korpus.sqlite")

    if DIST.exists():
        shutil.rmtree(DIST)
    shutil.copytree(SAJT / "staticno", DIST)

    nedelje = po_nedeljama(novosti(k))
    upisi("index.html", strana_pretraga(k, nedelje))
    upisi("propisi/index.html", strana_propisi(k))
    for akt_id in k.akti:
        upisi(f"propisi/{akt_id}/index.html", strana_akta(k, akt_id))
    for putanja, html_strane in strana_nalazi(k).items():
        upisi(putanja, html_strane)
    upisi("novo/index.html", strana_novo(k, nedelje))
    upisi("novo/rss.xml", rss(nedelje))
    upisi("o-projektu/index.html", strana_o_projektu(k))
    upisi("mcp/index.html", strana_mcp(k))
    upisi("provera-predloga/index.html", strana_provera_predloga(k))
    upisi("stanje/index.html", strana_stanje(k))
    upisi("404.html", strana(k, "Stranica nije pronađena",
                             '<h1>Stranica nije pronađena</h1><p><a href="/">Pretraga</a> · <a href="/propisi/">Propisi</a></p>'))
    upisi("stanje.json", json.dumps({
        "azurirano": k.meta.get("azurirano"), "najnoviji_glasnik": k.meta.get("najnoviji_glasnik"),
        "najnoviji_glasnik_datum": k.meta.get("najnoviji_glasnik_datum"), "pracenje_glasnika": k.meta.get("pracenje_glasnika"),
        "git_commit": k.meta.get("git_commit"), "izgradjeno": k.meta.get("izgradjeno"),
        # izdanje korpusa: mora biti jednako otisku u D1 (/api/v1/stanje), vidi mcp/skripte/objavi.py
        "otisak_korpusa": k.meta.get("otisak_korpusa"), "otisak_ulaza": k.meta.get("otisak_ulaza"),
    }, ensure_ascii=False, indent=1))
    upisi("nalazi-indeks.json", json.dumps(nalazi_indeks(k), ensure_ascii=False, separators=(",", ":")))
    # ceo korpus daleko premašuje granicu: ne pravi se JSON od više GB samo da bi se izmerio
    if sum(len(o["tekst"]) for o in k.odredbe.values() if o["nivo"] == "stav") <= PRETRAGA_JSON_MAX:
        pj = json.dumps(pretraga_json(k), ensure_ascii=False, separators=(",", ":"))
        if len(pj.encode()) <= PRETRAGA_JSON_MAX:
            upisi("pretraga.json", pj)

    fajlova = sum(1 for p in DIST.rglob("*") if p.is_file())
    preveliki = [(p, p.stat().st_size) for p in DIST.rglob("*") if p.is_file() and p.stat().st_size > PAGES_MAX_BAJTOVA]
    for p, b in preveliki:
        print(f"GREŠKA: {p.relative_to(DIST)} ima {b / 2**20:.1f} MiB; Cloudflare Pages prima do 25 MiB", file=sys.stderr)
    if preveliki:
        return 1
    print(f"sajt/dist: {fajlova} fajlova, {len(k.akti)} akata, {len(nedelje)} nedelja u „Šta je novo“")
    return 0


if __name__ == "__main__":
    sys.exit(main())
