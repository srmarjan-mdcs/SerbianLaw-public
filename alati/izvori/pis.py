#!/usr/bin/env python3
"""Adapter za Pravno-informacioni sistem RS (PIS), talasi 0–1 plana.

Sve ide kroz `mreza.Klijent` (1 zahtev na 5 s po sajtu, keš, robots.txt,
povlačenje). Prekid je bezbedan: ponovno pokretanje iste komande preskače sve
što je već u kešu i nastavlja tamo gde je stalo.

Komande:
    popis     stablo oblasti registra (`menu`) i spisak akata po oblasti
              (`DI REG/GetRegActs`) → registar/pis/oblasti.json,
              registar/pis/popis.jsonl
    detalji   za akte iz popisa (podrazumevano: Ustav, ustavni zakoni, zakoni i
              zakonici, i sa pridevom: „Царински закон“, „Кривични законик“):
              metapodaci, ELI, istorija verzija, upućivanja i tekst
              → registar/akti.jsonl (spaja se po guid-u, ništa se ne briše),
              tekstovi u <keš>/pis/tekstovi/
    pdf       akti koje PIS nudi samo kao PDF (bez HTML teksta): PDF u
              <keš>/pis/pdf/, spisak u registar/pis/pdf.jsonl, a izabrane
              vrste (zakoni) i u registar/akti.jsonl sa pokrivenošću `pdf`
    sve       popis, detalji (zakoni), pdf, pa detalji za sve ostale akte sa
              tekstom, tj. podzakonske (`--treca-faza`); za rad u pozadini
    stanje    kratak izveštaj o napretku

Upotreba:
    python alati/izvori/pis.py sve [--kes PUTANJA] [--vrste ustav,ustavni_zakon,zakon,zakonik]
    python alati/izvori/pis.py detalji --ogranicenje 5      # test na 5 akata
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mreza import KOREN_REPOA, Klijent, SajtNedostupan  # noqa: E402
import budan  # noqa: E402

REG = "https://reg.pravno-informacioni-sistem.rs/api/"
DI = "https://di.pravno-informacioni-sistem.rs/"
PORTAL = "https://www.pravno-informacioni-sistem.rs/"
REGISTAR = KOREN_REPOA / "registar"
PODRAZUMEVANI_KES = KOREN_REPOA.parent / "SerbianLaw-kes"
# Toliko akata zaredom sa greškom znači da nešto nije u redu sa izvorom: staje se.
MAX_UZASTOPNIH_LOSIH_AKATA = 10

# ---------------------------------------------------------------- pomoćno --

_CIR = dict(zip("абвгдђежзијклљмнњопрстћуфхцчџшАБВГДЂЕЖЗИЈКЛЉМНЊОПРСТЋУФХЦЧЏШ",
                ["a", "b", "v", "g", "d", "đ", "e", "ž", "z", "i", "j", "k", "l", "lj", "m", "n", "nj",
                 "o", "p", "r", "s", "t", "ć", "u", "f", "h", "c", "č", "dž", "š",
                 "A", "B", "V", "G", "D", "Đ", "E", "Ž", "Z", "I", "J", "K", "L", "Lj", "M", "N", "Nj",
                 "O", "P", "R", "S", "T", "Ć", "U", "F", "H", "C", "Č", "Dž", "Š"]))
_ASCII = str.maketrans({"č": "c", "ć": "c", "š": "s", "ž": "z", "đ": "dj"})


def latinica(s: str) -> str:
    return "".join(_CIR.get(c, c) for c in s)


def slug(s: str, max_duzina: int = 90) -> str:
    s = latinica(s).lower().translate(_ASCII)
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:max_duzina].rstrip("-")


def upisi_atomicno(putanja: Path, tekst: str):
    putanja.parent.mkdir(parents=True, exist_ok=True)
    tmp = putanja.with_suffix(putanja.suffix + ".tmp")
    tmp.write_text(tekst, "utf-8", newline="\n")
    os.replace(tmp, putanja)


def ucitaj_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text("utf-8").splitlines() if x.strip()]


def jsonl(redovi) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in redovi)


LOG_FAJL: Path | None = None


def log(*a):
    red = " ".join([time.strftime("%Y-%m-%d %H:%M:%S"), *map(str, a)])
    if sys.stdout is not None:  # pythonw nema konzolu
        print(red, flush=True)
    if LOG_FAJL:
        with open(LOG_FAJL, "a", encoding="utf-8") as f:
            f.write(red + "\n")


class NeocekivanOdgovor(RuntimeError):
    """PIS je vratio nešto što nije očekivani JSON (status ≠ 200 ili HTML)."""


def json_ili_greska(k: Klijent, url: str):
    o = k.get(url)
    if o.status != 200:
        raise NeocekivanOdgovor(f"HTTP {o.status} za {url}")
    try:
        return o.json()
    except ValueError as e:
        raise NeocekivanOdgovor(f"nije JSON ({e}) za {url}: {o.tekst()[:120]!r}") from None


# ------------------------------------------------------------------ popis --

RED_RE = re.compile(
    r'<td class="sadrzajHier[^"]*">(?P<hier>[^<]*)</td>\s*'
    r'<td class="sadrzajDiv[^"]*">\s*'
    r'<a [^>]*href="(?P<href>[^"]*)"[^>]*>(?P<vrsta>.*?)</a>\s*'
    r'<label class="sadrzajMiddle[^"]*">(?P<naziv>.*?)</label>\s*'
    r'(?:<label class="sadrzajRight[^"]*">(?P<glasnik>.*?)</label>)?',
    re.S)
NADNASLOV_RE = re.compile(r'<td colspan="2" class="sadrzajNadNaslov[^"]*">(.*?)</td>', re.S)
PODNASLOV_RE = re.compile(r'<td colspan="2" class="sadrzajPodNaslov[^"]*">(.*?)</td>', re.S)
GUID_RE = re.compile(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})")


def _cist(s: str | None) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def parsiraj_oblast(telo: str) -> list[dict]:
    """HTML iz `REG/GetRegActs` → spisak akata. Hijerarhija (`1`, `1.1`, …)
    govori koji su akti doneti na osnovu kog (podzakonski ispod zakona).

    Svaki akt je u svojoj tabeli. Nadnaslov (npr. „АКТИ РЕПУБЛИЧКЕ ИЗБОРНЕ
    КОМИСИЈЕ“) stoji samo uz prvi akt grupe i važi za braću koja slede (isti
    roditelj u hijerarhiji), dok ne počne novo podstablo ili nova grupa.
    Podnaslov ispod akta je napomena uz taj akt."""
    akti = []
    grupe: dict[str, str] = {}  # roditelj u hijerarhiji → tekući nadnaslov
    for blok in re.split(r'(?=<table id="searchResultDTODetailsTable)', telo):
        r = RED_RE.search(blok)
        if not r:
            continue
        hier = r.group("hier").strip()
        roditelj = hier.rsplit(".", 1)[0] if "." in hier else ""
        if hier == "1":
            grupe.clear()  # nov odeljak liste
        for kljuc in [x for x in grupe if x == hier or x.startswith(hier + ".")]:
            del grupe[kljuc]  # novo podstablo ne nasleđuje grupe prethodnog
        if (m := NADNASLOV_RE.search(blok)) and (nn := _cist(m.group(1))):
            grupe[roditelj] = nn.rstrip(":").strip()
        pn = PODNASLOV_RE.search(blok)
        napomena = _cist(pn.group(1)) if pn else ""
        g = GUID_RE.search(r.group("href") or "")
        glasnik = _cist(r.group("glasnik")).lstrip(": ").strip()
        vrsta = _cist(r.group("vrsta"))
        naziv = _cist(r.group("naziv"))
        akti.append({
            "guid": g.group(1) if g else None,
            "href": r.group("href"),
            "hijerarhija": hier,
            "vrsta": vrsta,
            "naziv": f"{vrsta} {naziv}".strip(),
            "glasnik": [x.strip() for x in glasnik.split(",") if x.strip()],
            "grupa": grupe.get(roditelj),
            "napomena": napomena if napomena.strip("_ ") else None,
        })
    return akti


def _cvorovi(stablo, put=()):
    for n in stablo:
        p = put + ({"id": n["id"], "naziv": n["name"].strip()},)
        yield n, p
        yield from _cvorovi(n.get("children") or [], p)


def popis(k: Klijent, ogranicenje: int | None = None) -> list[dict]:
    meni = json_ili_greska(k, REG + "menu")
    cvorovi = list(_cvorovi(meni))
    log(f"popis: {len(cvorovi)} oblasti u stablu registra")
    redovi = []
    for i, (n, put) in enumerate(cvorovi[:ogranicenje] if ogranicenje else cvorovi, 1):
        if n["level"] == 1:
            continue  # koreni (Republički propisi, Prosveta, Međunarodni ugovori) nemaju sopstvene akte
        o = k.get(DI + f"REG/GetRegActs?areaId={n['id']}")
        if o.status != 200:
            raise NeocekivanOdgovor(f"oblast {n['id']}: HTTP {o.status}")
        akti = parsiraj_oblast(o.tekst())
        for a in akti:
            a["oblast_id"] = n["id"]
            a["oblast_put"] = [x["naziv"] for x in put]
        redovi.extend(akti)
        if not o.iz_kesa:
            log(f"  [{i}/{len(cvorovi)}] {put[-1]['naziv'][:60]}: {len(akti)} akata")
    if ogranicenje:
        log(f"popis (proba, ne upisuje se): {len(redovi)} unosa")
        return redovi
    upisi_atomicno(REGISTAR / "pis" / "oblasti.json", json.dumps(meni, ensure_ascii=False, indent=1))
    upisi_atomicno(REGISTAR / "pis" / "popis.jsonl", jsonl(redovi))
    log(f"popis: {len(redovi)} unosa, {len({r['guid'] for r in redovi})} različitih akata")
    return redovi


# ---------------------------------------------------------------- detalji --

# Ključ vrste akta (vrsta_akta) za --vrste i polje `vrsta` u registru. Vrsta u
# PIS-u je prva reč (ili dve) naslova, pa zakon ima i oblike „Царински закон“,
# „Породични закон“, „Кривични законик“, „Уставни закон“, a ponekad i latinično
# slovo istog izgleda u ćiriličnoj reči („Зaкoн“).
VRSTE_ZAKONA = ("ustav", "ustavni_zakon", "zakon", "zakonik")
_LAT_U_CIR = str.maketrans("ABCEHKMOPTXYacejopxyt", "АВСЕНКМОРТХУасејорхут")
_CIR_SLOVO = re.compile(r"[а-шђјљњћџА-ШЂЈЉЊЋЏ]")


def ispravi_pismo(s: str) -> str:
    """Latinična slova istog izgleda u ćiriličnoj reči → ćirilica („Зaкoн“ → „Закон“).
    Samo za prepoznavanje vrste akta: u nazivima je latinično C/B dvosmisleno (Ц/С, Б/В)."""
    return re.sub(r"\w+", lambda m: m.group(0).translate(_LAT_U_CIR)
                  if _CIR_SLOVO.search(m.group(0)) else m.group(0), s or "")


def vrsta_akta(vrsta_pis: str) -> str:
    """„Закон“, „Царински закон“, „Зaкoн“ → zakon; „Кривични законик“ → zakonik;
    „Уставни закон“ → ustavni_zakon; „Устав“ → ustav; ostalo: slug („Уредбa“ → uredba)."""
    v = re.sub(r"\s+", " ", ispravi_pismo(vrsta_pis)).strip().lower()
    if v == "устав":
        return "ustav"
    if v == "уставни закон":
        return "ustavni_zakon"
    if v.endswith("законик"):
        return "zakonik"
    if v.endswith("закон"):
        return "zakon"
    return slug(v)


def izaberi(redovi: list[dict], vrste: list[str]) -> list[dict]:
    """Jedan unos po aktu; ako se akt javlja u više oblasti, sve se čuvaju
    u `oblasti` (prva je glavna)."""
    dozvoljene = set(vrste)
    sve_vrste = "sve" in vrste  # svi akti sa HTML tekstom, i podzakonski
    po_guidu: dict[str, dict] = {}
    for r in redovi:
        if not r["guid"] or not (sve_vrste or vrsta_akta(r["vrsta"]) in dozvoljene):
            continue
        o = {"id": r["oblast_id"], "put": r["oblast_put"]}
        if r["guid"] in po_guidu:
            if o not in po_guidu[r["guid"]]["oblasti"]:
                po_guidu[r["guid"]]["oblasti"].append(o)
        else:
            po_guidu[r["guid"]] = {**r, "oblasti": [o]}
    izbor = list(po_guidu.values())
    # zakoni pre podzakonskih (kod `sve` su zakoni već u kešu), međunarodni ugovori na kraj
    izbor.sort(key=lambda r: (vrsta_akta(r["vrsta"]) not in VRSTE_ZAKONA,
                              r["oblast_put"][0].startswith("МЕЂУНАРОДНИ")))
    return izbor


def detalji_akta(k: Klijent, r: dict, kes: Path) -> dict:
    g = r["guid"]
    pogled = json_ili_greska(k, REG + f"GetLawActViewByGuid?guid={g}")
    aid = pogled.get("id")
    if not aid:
        raise NeocekivanOdgovor(f"GetLawActViewByGuid bez id za {g}")
    eli = json_ili_greska(k, REG + f"GetEliInfoByGuid?guid={g}")
    verzije = json_ili_greska(k, REG + f"GetLawActTimeline?guid={g}")
    upucivanja = json_ili_greska(k, REG + f"GetGlobalActReferencesByLawActId?lawActId={aid}")
    tekst = k.get(REG + f"viewAct/{g}?lawActId={aid}")
    if tekst.status == 200:
        upisi_atomicno(kes / "pis" / "tekstovi" / f"{g}.html", tekst.tekst())

    veze = []
    for grupa, v in (upucivanja or {}).items():
        for a in (v or {}).get("lawActs") or []:
            m = re.search(r"(?:regActId|actId)=(\d+)", a.get("inlineUrl") or "")
            veze.append({"tip": grupa, "tip_naziv": v.get("actReferenceTypeName"),
                         "naziv": a.get("name"), "pis_id": int(m.group(1)) if m else a.get("id"),
                         "izvor": "reg" if "doctype=reg" in (a.get("inlineUrl") or "") else "glasnik"})
    eli_putanja = "/" + eli["eliLink"].removesuffix("/reg") if eli.get("hasEli") and eli.get("eliLink") else None
    naziv = pogled.get("baseTitle") or r["naziv"]
    glasnici = list(reversed([x["name"].split(":")[-1].strip() for x in pogled.get("links") or []]))
    return {
        "eli": eli_putanja,
        "id": slug(naziv),  # jedinstvenost obezbeđuje spoji_akte()
        "naziv": naziv,
        "naziv_lat": latinica(naziv),
        "vrsta": vrsta_akta(r["vrsta"]),
        "oblast": r["oblast_put"],
        "oblast_id": r["oblast_id"],
        "oblasti": r.get("oblasti", [{"id": r["oblast_id"], "put": r["oblast_put"]}]),
        "grupa": r.get("grupa"),
        "glasnik": ([{"broj": b, "uloga": "osnovni" if i == 0 else "izmene"} for i, b in enumerate(glasnici)]
                    or [{"broj": b, "uloga": None} for b in r["glasnik"]]),
        "status": "važeći",  # registar PIS sadrži važeće propise
        "verzije": [{"pis_id": v.get("id"), "primena_od": (v.get("versionApplicationDate") or "")[:10]}
                    for v in verzije or []],
        "prethodne_verzije": [{"guid": p.get("url"), "pis_id": p.get("regId"), "naziv": p.get("name")}
                              for p in pogled.get("previousVersions") or []],
        "veze": veze,
        "prilozi": [a.get("name") for a in pogled.get("attachments") or []],
        "izvori": {"pis": {"guid": g, "id": aid, "verzija_guid": pogled.get("versionGuid"),
                           "url": f"{PORTAL}reg/viewAct/{g}",
                           "tekst": f"{REG}viewAct/{g}?lawActId={aid}",
                           "tekst_http": tekst.status}},
        "pokrivenost": "tekst" if tekst.status == 200 else "samo-registar",
    }


def _godina_osnovnog(a: dict) -> str | None:
    for gl in a.get("glasnik") or []:
        if m := re.search(r"/(\d{4})", gl.get("broj") or ""):
            return m.group(1)
    return None


def kljuc_akta(a: dict) -> str:
    """Trajni ključ akta u akti.jsonl: PIS guid, a za akte samo u PDF-u `pdf:<regId>`."""
    p = a["izvori"]["pis"]
    return p.get("guid") or f"pdf:{p['reg_id']}"


def spoji_akte(postojeci: list[dict], novi: list[dict]) -> list[dict]:
    """Spaja po PIS guid-u (novi unos zamenjuje stari), čuva redosled i
    obezbeđuje jedinstven `id`: postojeći akti zadržavaju svoj `id`, a nov akt
    sa zauzetim `id`-jem dobija sufiks godine osnovnog glasnika, pa broja
    glasnika, pa početak guid-a (plan 3.2)."""
    guid = kljuc_akta
    po_guidu = {guid(a): a for a in postojeci}
    redosled = [guid(a) for a in postojeci]
    for a in novi:
        if guid(a) not in po_guidu:
            redosled.append(guid(a))
        elif po_guidu[guid(a)].get("id"):
            a = {**a, "id": po_guidu[guid(a)]["id"]}  # ID je trajan kad je jednom dodeljen
        po_guidu[guid(a)] = a
    zauzeti: set[str] = set()
    rezultat = []
    for g in redosled:
        a = po_guidu[g]
        osnova = a["id"]
        kandidati = [osnova]
        if god := _godina_osnovnog(a):
            kandidati.append(f"{osnova}-{god}")
        if a.get("glasnik"):
            kandidati.append(f"{osnova}-{slug(a['glasnik'][0]['broj'])}")
        kandidati.append(f"{osnova}-{slug(g) if g.startswith('pdf:') else g[:8]}")
        a["id"] = next(x for x in kandidati if x not in zauzeti)
        zauzeti.add(a["id"])
        rezultat.append(a)
    return rezultat


def detalji(k: Klijent, redovi: list[dict], vrste: list[str], kes: Path, ogranicenje: int | None = None):
    izbor = izaberi(redovi, vrste)
    if ogranicenje:
        izbor = izbor[:ogranicenje]
    log(f"detalji: {len(izbor)} akata ({', '.join(vrste)})")
    izlaz = REGISTAR / "akti.jsonl"
    novi, greske, zaredom = [], [], 0
    stanje_fajl = kes / "pis" / "stanje.json"
    t0, mrezni0 = time.time(), k.broj_mreznih

    def sacuvaj():
        upisi_atomicno(izlaz, jsonl(spoji_akte(ucitaj_jsonl(izlaz), novi)))
        novi.clear()

    for i, r in enumerate(izbor, 1):
        try:
            novi.append(detalji_akta(k, r, kes))
            zaredom = 0
        except SajtNedostupan:
            sacuvaj()
            raise
        except Exception as e:  # jedan loš akt ne zaustavlja ceo posao …
            greske.append({"guid": r["guid"], "naziv": r["naziv"], "greska": repr(e)})
            log(f"  ! {r['naziv'][:70]}: {e!r}")
            zaredom += 1
            if zaredom >= MAX_UZASTOPNIH_LOSIH_AKATA:  # … ali niz grešaka zaustavlja
                sacuvaj()
                raise SajtNedostupan(f"{zaredom} akata zaredom sa greškom (poslednja: {e!r})")
        if i % 25 == 0 or i == len(izbor):
            sacuvaj()
            mrezni = k.broj_mreznih - mrezni0
            po_zahtevu = max((time.time() - t0) / max(mrezni, 1), k.pauza_s)
            preostalo = (len(izbor) - i) * 5 * po_zahtevu / 3600
            st = {"vreme": time.strftime("%Y-%m-%dT%H:%M:%S"), "faza": "detalji", "obradjeno": i,
                  "ukupno": len(izbor), "gresaka": len(greske),
                  "procena_preostalo_h": round(preostalo, 1)}
            upisi_atomicno(stanje_fajl, json.dumps(st, ensure_ascii=False, indent=1))
            log(f"  {i}/{len(izbor)} akata, grešaka {len(greske)}, preostalo najviše oko {preostalo:.1f} h")
    if greske:  # dopuna, da treća faza ne obriše greške iz prve
        nove = {g["guid"] for g in greske}
        stare = [g for g in ucitaj_jsonl(REGISTAR / "pis" / "greske.jsonl") if g["guid"] not in nove]
        upisi_atomicno(REGISTAR / "pis" / "greske.jsonl", jsonl(stare + greske))
    return len(izbor) - len(greske)


# -------------------------------------------------------------------- pdf --

PDF_HREF_RE = re.compile(r"/viewPdf/(\d+)")


def pdf_akti(redovi: list[dict], prioritetne_vrste: list[str] | None = None) -> list[dict]:
    """Akti koje PIS nudi samo kao PDF (`viewPdf/<regId>`, bez guid-a),
    jedan unos po regId-u, sa svim oblastima u kojima se javljaju.
    Redosled: prvo prioritetne vrste (podrazumevano VRSTE_ZAKONA),
    a unutar svake grupe republički propisi pre međunarodnih ugovora."""
    po_id: dict[int, dict] = {}
    for r in redovi:
        if r["guid"] or not (m := PDF_HREF_RE.search(r.get("href") or "")):
            continue
        rid = int(m.group(1))
        o = {"id": r["oblast_id"], "put": r["oblast_put"]}
        if rid in po_id:
            if o not in po_id[rid]["oblasti"]:
                po_id[rid]["oblasti"].append(o)
        else:
            po_id[rid] = {**r, "reg_id": rid, "oblasti": [o]}
    dozvoljene = set(prioritetne_vrste if prioritetne_vrste is not None else VRSTE_ZAKONA)
    return sorted(
        po_id.values(),
        key=lambda r: (vrsta_akta(r["vrsta"]) not in dozvoljene, r["oblast_put"][0].startswith("МЕЂУНАРОДНИ")),
    )


def pdf_unos(r: dict, putanja: Path | None, status: int | None, telo: bytes | None = None) -> dict:
    naziv = r["naziv"]
    if telo is not None:
        sha = hashlib.sha256(telo).hexdigest()
        bajtova = len(telo)
    elif putanja is not None:
        sadrzaj = putanja.read_bytes()
        sha = hashlib.sha256(sadrzaj).hexdigest()
        bajtova = len(sadrzaj)
    else:
        sha, bajtova = None, None
    ima_pdf = telo is not None or putanja is not None
    return {
        "eli": None,
        "id": slug(naziv),
        "naziv": naziv,
        "naziv_lat": latinica(naziv),
        "vrsta": vrsta_akta(r["vrsta"]),
        "oblast": r["oblast_put"],
        "oblast_id": r["oblast_id"],
        "oblasti": r["oblasti"],
        "grupa": r.get("grupa"),
        "glasnik": [{"broj": b, "uloga": "osnovni" if i == 0 else "izmene"} for i, b in enumerate(r["glasnik"])],
        "status": "važeći",
        "veze": [],
        "izvori": {"pis": {"guid": None, "reg_id": r["reg_id"],
                           "url": f"{PORTAL}viewPdf/{r['reg_id']}",
                           "pdf": f"{REG}viewPdf?actId={r['reg_id']}", "pdf_http": status,
                           "sha256": sha, "bajtova": bajtova}},
        "pokrivenost": "pdf" if ima_pdf else "samo-registar",
    }


def preuzmi_pdf(k: Klijent, redovi: list[dict], vrste: list[str], kes: Path, ogranicenje: int | None = None):
    """Preuzima PDF-ove (1 zahtev po aktu; sirovi PDF ide pravo u
    <keš>/pis/pdf/<regId>.pdf, bez dupliranja u kešu odgovora). Svi idu u
    registar/pis/pdf.jsonl, a izabrane vrste (`--vrste`) i u registar/akti.jsonl."""
    svi = pdf_akti(redovi, prioritetne_vrste=vrste)
    if ogranicenje:
        svi = svi[:ogranicenje]
    dozvoljene = set(vrste)
    log(f"pdf: {len(svi)} akata samo u PDF-u")
    fascikla = kes / "pis" / "pdf"
    fascikla.mkdir(parents=True, exist_ok=True)
    pdf_fajl = REGISTAR / "pis" / "pdf.jsonl"
    akti_fajl = REGISTAR / "akti.jsonl"
    vec_u_pdf = {kljuc_akta(a) for a in ucitaj_jsonl(pdf_fajl) if a.get("pokrivenost") == "pdf"}
    vec_u_akti = {kljuc_akta(a) for a in ucitaj_jsonl(akti_fajl) if a.get("pokrivenost") == "pdf"}
    unosi, greske, zaredom = [], [], 0
    izabrani: list[dict] = []

    def sacuvaj():
        if not unosi:
            return
        upisi_atomicno(pdf_fajl, jsonl(spoji_akte(ucitaj_jsonl(pdf_fajl), unosi)))
        za_akte = [u for u, r in zip(unosi, izabrani) if vrsta_akta(r["vrsta"]) in dozvoljene]
        if za_akte:
            upisi_atomicno(akti_fajl, jsonl(spoji_akte(ucitaj_jsonl(akti_fajl), za_akte)))
        unosi.clear()
        izabrani.clear()

    try:
        for i, r in enumerate(svi, 1):
            cilj = fascikla / f"{r['reg_id']}.pdf"
            kljuc = f"pdf:{r['reg_id']}"
            treba_u_akte = vrsta_akta(r["vrsta"]) in dozvoljene
            if cilj.exists() and kljuc in vec_u_pdf and (not treba_u_akte or kljuc in vec_u_akti):
                continue  # već preuzet i upisan u registre: bez ponovnog čitanja sa diska
            status = 200 if cilj.exists() else None
            telo: bytes | None = None
            if not cilj.exists():
                o = k.get(f"{REG}viewPdf?actId={r['reg_id']}", kes=False)
                status = o.status
                if o.status == 200 and b"%PDF-" in o.telo[:1024]:
                    tmp = cilj.with_suffix(f".{os.getpid()}.tmp")
                    tmp.write_bytes(o.telo)
                    os.replace(tmp, cilj)
                    telo = o.telo
                    zaredom = 0
                else:
                    greske.append({"reg_id": r["reg_id"], "naziv": r["naziv"], "status": o.status,
                                   "pocetak": o.telo[:80].decode("latin-1")})
                    log(f"  ! PDF {r['reg_id']} {r['naziv'][:60]}: HTTP {o.status}")
                    zaredom += 1
                    if zaredom >= MAX_UZASTOPNIH_LOSIH_AKATA:
                        raise SajtNedostupan(f"{zaredom} PDF-ova zaredom nije uspelo (poslednji HTTP {o.status})")
            unosi.append(pdf_unos(r, cilj if cilj.exists() else None, status, telo=telo))
            izabrani.append(r)
            if i % 50 == 0 or i == len(svi):
                sacuvaj()
                preostalo = (len(svi) - i) * (k.pauza_s + k.odstupanje_s / 2) / 3600
                upisi_atomicno(kes / "pis" / "stanje.json", json.dumps(
                    {"vreme": time.strftime("%Y-%m-%dT%H:%M:%S"), "faza": "pdf", "obradjeno": i,
                     "ukupno": len(svi), "gresaka": len(greske), "procena_preostalo_h": round(preostalo, 1)},
                    ensure_ascii=False, indent=1))
                log(f"  pdf {i}/{len(svi)}, grešaka {len(greske)}, preostalo oko {preostalo:.1f} h")
    finally:
        sacuvaj()
        if greske:
            upisi_atomicno(REGISTAR / "pis" / "greske-pdf.jsonl", jsonl(greske))
    return len(svi) - len(greske)


# ------------------------------------------------------------------- main --

def ucitaj_popis() -> list[dict]:
    p = REGISTAR / "pis" / "popis.jsonl"
    if not p.exists():
        sys.exit("Nema registar/pis/popis.jsonl: prvo pokreni `popis`.")
    return ucitaj_jsonl(p)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("komanda", choices=["popis", "detalji", "pdf", "sve", "stanje"])
    ap.add_argument("--kes", type=Path, default=Path(os.environ.get("SERBIANLAW_KES", PODRAZUMEVANI_KES)))
    ap.add_argument("--vrste", default=",".join(VRSTE_ZAKONA))
    ap.add_argument("--ponovi", type=int, default=5,
                    help="koliko puta ponoviti ceo posao posle neočekivane greške (ne posle blokade)")
    ap.add_argument("--treca-faza", default="sve",
                    help="kod `sve`: vrste za fazu posle PDF-ova (podrazumevano `sve`: svi akti sa "
                         "tekstom, tj. i podzakonski); prazno = bez treće faze")
    ap.add_argument("--ogranicenje", type=int, help="samo prvih N oblasti/akata (za test)")
    ap.add_argument("--pauza", type=float, default=5.0, help="sekundi između zahteva istom sajtu (min. 5)")
    ap.add_argument("--dnevni-budzet", type=int, help="najviše zahteva po sajtu dnevno (plan 3.6)")
    ap.add_argument("--log", type=Path, help="dopisuj dnevnik i u ovaj fajl")
    a = ap.parse_args(argv)
    global LOG_FAJL
    if a.log:
        a.log.parent.mkdir(parents=True, exist_ok=True)
        LOG_FAJL = a.log

    if a.komanda == "stanje":
        f = a.kes / "pis" / "stanje.json"
        print(f.read_text("utf-8") if f.exists() else "Nema stanja.")
        return 0

    budan.drzi_budnim()
    k = Klijent(a.kes, pauza_s=max(a.pauza, 5.0), dnevni_budzet=a.dnevni_budzet, log=log)
    vrste = [v.strip() for v in a.vrste.split(",") if v.strip()]
    try:
        for pokusaj in range(1, a.ponovi + 2):
            kod = _pokreni(a, k, vrste)
            if kod != 1 or pokusaj > a.ponovi:
                return kod
            # neočekivana greška (npr. prekinut prenos): posle pauze ispočetka;
            # urađeno se čita iz keša, pa ponavljanje ne opterećuje sajt
            log(f"ponovni pokušaj {pokusaj}/{a.ponovi} za 10 min")
            time.sleep(600)
        return 1
    finally:
        budan.pusti()


def _pokreni(a, k: Klijent, vrste: list[str]) -> int:
    try:
        if a.komanda in ("popis", "sve"):
            redovi = popis(k, a.ogranicenje if a.komanda == "popis" else None)
        else:
            redovi = ucitaj_popis()
        if a.komanda in ("detalji", "sve"):
            n = detalji(k, redovi, vrste, a.kes, a.ogranicenje)
            log(f"gotovo: {n} akata obrađeno u registar/akti.jsonl, {k.broj_mreznih} mrežnih zahteva")
        if a.komanda in ("pdf", "sve"):
            n = preuzmi_pdf(k, redovi, vrste, a.kes, a.ogranicenje)
            log(f"gotovo: {n} PDF-ova u registar/pis/pdf.jsonl, {k.broj_mreznih} mrežnih zahteva")
        if a.komanda == "sve" and a.treca_faza.strip():
            n = detalji(k, redovi, [v.strip() for v in a.treca_faza.split(",") if v.strip()], a.kes,
                        a.ogranicenje)
            log(f"gotovo (treća faza): {n} akata u registar/akti.jsonl, {k.broj_mreznih} mrežnih zahteva")
    except SajtNedostupan as e:
        log(f"STOP: {e}. Pokreni ponovo kasnije; nastavlja se iz keša.")
        return 2
    except Exception:
        import traceback
        log("GREŠKA:\n" + traceback.format_exc())
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
