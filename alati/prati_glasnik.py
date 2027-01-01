#!/usr/bin/env python3
"""Praćenje „Službenog glasnika RS“: nalazi nove i izmenjene akte i upisuje ih kao nove verzije.

Izvor je besplatni registar PIS-a (isti kao za korpus). Registar uz svaki akt navodi brojeve glasnika, pa
se novi brojevi nalaze poređenjem svežeg popisa sa `registar/pis/popis.jsonl` (stanje do kog je korpus
obrađen). Tok (svaki korak može posebno, prekid je bezbedan jer se nastavlja iz keša):

  provera    1 zahtev: najnoviji akti registra; kaže ima li novog broja (izlaz 0 = nema, 10 = ima,
             3 = nije poznato jer je PIS vratio praznu listu: tada odlučuje `popis`)
  popis      svež popis registra u kešu (412 zahteva, oko 45 min) i poređenje → izmene.json
  preuzmi    metapodaci, istorija verzija i tekst izmenjenih i novih akata (5 zahteva po aktu)
  primeni    bez mreže: registar, novi tekst u `propisi/`, raniji tekst izmenjenih članova u
             `istorija.json`, izveštaj u `registar/pracenje/<datum>.md` i `.json`
  sve        popis + preuzmi + primeni

Pravila:
  * Akt čiji prečišćeni tekst još nije ažuriran, ili nova verzija ne može da se razloži, ostaje kakav je
    bio; njegov red u `popis.jsonl` se ne pomera, pa ga sledeće praćenje ponovo uzima („čeka“).
  * Zakon ili podzakonski akt koji je nov u registru ulazi u korpus. Samo u registru ostaje akt čiji se
    tekst ne može razložiti (npr. objavljen je samo PDF).
  * Akt koji je nestao iz registra ne briše se: `status` u meta.json postaje „nije u registru važećih
    propisa“, a izveštaj ga navodi za proveru.
  * Akti koje PIS daje samo kao PDF se navode u izveštaju; ne preuzimaju se ovde.

Upotreba:
    python alati/prati_glasnik.py sve [--kes DIR] [--datum GGGG-MM-DD]

Keš je poseban po danu praćenja (`<keš>/pracenje/<datum>`): trajni keš bi vratio stare odgovore.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
sys.path.insert(0, str(ROOT / "alati" / "izvori"))
import ingest  # noqa: E402
import istorija  # noqa: E402
import izmene_clanova  # noqa: E402
import pis  # noqa: E402
import pis_tekst  # noqa: E402
import uvoz_podzakonskih as podz  # noqa: E402
import uvoz_zakona as zak  # noqa: E402
from mreza import Klijent, SajtNedostupan  # noqa: E402

REGISTAR = ROOT / "registar"
POPIS = REGISTAR / "pis" / "popis.jsonl"
AKTI = REGISTAR / "akti.jsonl"
IZOSTAVLJENI = REGISTAR / "izostavljeni-akti.json"
IZVESTAJI = REGISTAR / "pracenje"
NIJE_U_REGISTRU = "nije u registru važećih propisa"
BROJ_RE = re.compile(r"(\d{1,3})/(\d{4,5})(?!\d)")
# Popis sa manje akata od ovog udela starog znači nepotpun odgovor, ne masovno ukidanje propisa.
NAJMANJI_UDEO = 0.98


# --------------------------------------------------------------------------- poređenje popisa

def _godina(g: str) -> str:
    """PIS ponekad ima cifru viška u godini („124/20026-6“): tada najkasnija moguća godina bez jedne cifre."""
    if len(g) == 4:
        return g
    moguce = [x for i in range(len(g)) if 1945 <= int(x := g[:i] + g[i + 1:]) <= dt.date.today().year]
    return max(moguce, default=g[:4])


def brojevi(glasnik: list[str]) -> list[str]:
    """[„47/2023-3“, „129/2026-24“] → [„47/2023“, „129/2026“], bez ponavljanja, istim redom."""
    return list(dict.fromkeys(f"{int(m.group(1))}/{_godina(m.group(2))}"
                              for g in glasnik if (m := BROJ_RE.match(g.strip()))))


def kljuc_broja(b: str) -> tuple[int, int]:
    n, g = b.split("/")
    return int(g), int(n)


def _kljuc(r: dict) -> str:
    return r["guid"] or r["href"]


def uporedi_popise(stari: list[dict], novi: list[dict]) -> dict[str, list[dict]]:
    """{novi, izmenjeni, uklonjeni}; akt je jedan bez obzira na broj oblasti u kojima se javlja."""
    a, b = {}, {}
    for d, redovi in ((a, stari), (b, novi)):
        for r in redovi:
            d.setdefault(_kljuc(r), r)

    def opis(r: dict, brojevi_: list[str]) -> dict:
        return {"kljuc": _kljuc(r), "guid": r["guid"], "naziv": r["naziv"], "vrsta": pis.vrsta_akta(r["vrsta"]),
                "brojevi": brojevi_}
    out = {"novi": [], "izmenjeni": [], "uklonjeni": []}
    for k, r in b.items():
        if k not in a:
            out["novi"].append(opis(r, brojevi(r["glasnik"])))
        elif dodati := [x for x in brojevi(r["glasnik"]) if x not in brojevi(a[k]["glasnik"])]:
            out["izmenjeni"].append(opis(r, dodati))
    out["uklonjeni"] = [opis(r, brojevi(r["glasnik"])) for k, r in a.items() if k not in b]
    return out


def najnoviji_broj(popis: list[dict]) -> str:
    return max((x for r in popis for x in brojevi(r["glasnik"])), key=kljuc_broja)


def spoji_popis(stari: list[dict], novi: list[dict], cekaju: set[str]) -> list[dict]:
    """Novi popis, osim za akte koji čekaju: njihovi redovi ostaju stari (nov akt koji čeka se izostavlja),
    pa ih sledeće poređenje ponovo nalazi."""
    stari_red = {(_kljuc(r), r["oblast_id"], r["hijerarhija"]): r for r in stari}
    po_kljucu = {_kljuc(r): r for r in stari}
    out = []
    for r in novi:
        k = _kljuc(r)
        if k not in cekaju:
            out.append(r)
        elif k in po_kljucu:
            s = stari_red.get((k, r["oblast_id"], r["hijerarhija"]), po_kljucu[k])
            out.append({**r, "glasnik": s["glasnik"]})
    return out


# izdavačeva napomena na početku propisa čije iznose Vlada ili ministar periodično usklađuje
USKLADJUJE_SE_RE = re.compile(r"[Уу]склађен\w* .{0,80}објављен[иа]? (?:је |су )?у |Динарски износи .{0,60}усклађују се")
ZAGLAVLJE = 14  # redova


def iznosi_se_uskladjuju(tekst: str) -> bool:
    """Novi iznosi menjaju prečišćen tekst, a broj Glasnika PIS ne dodaje među izmene akta, pa ih poređenje
    popisa ne vidi: tekst ovih propisa se proverava pri svakom praćenju."""
    return any(USKLADJUJE_SE_RE.search(r[:1500]) for r in tekst.splitlines()[:ZAGLAVLJE] if not r.startswith("На основу"))


def broj_uskladjivanja(stari: str, novi: str) -> str | None:
    """Najnoviji broj Glasnika iz zaglavlja novog teksta koga u zaglavlju starog nema."""
    def svi(t: str, redova: int | None = None) -> set[str]:
        t = "\n".join(t.splitlines()[:redova])
        return (set(re.findall(r"\b\d{1,3}/\d{4}\b", t))
                | {f"{b}/{g}" for b, g in re.findall(r"\b(\d{1,3})\.? од \d{1,2}\. ?\w+ (\d{4})", t)})
    return max(svi(novi, ZAGLAVLJE) - svi(stari, ZAGLAVLJE), key=kljuc_broja, default=None)


def brojevi_ispod_clana(tekst: str, broj: str) -> set[str]:
    """Brojevi Glasnika iz napomena ispod (osnovnog) člana: „****Службени гласник РС, број 115/2025“."""
    out, u_clanu = set(), False
    for r in ingest.u_latinicu(tekst).splitlines():
        if m := re.fullmatch(r"Član (\d+[a-zčćšđž]*)\.?\**", r.strip()):
            if u_clanu:
                break
            u_clanu = m.group(1) == broj
        elif u_clanu and re.match(r"\*+\d*\s*Službeni glasnik", r):
            out |= set(re.findall(r"\b\d{1,3}/\d{4}\b", r))
    return out


def raniji_iznosi_od(stari_tekst: str, stari_doc: dict, clanovi: list[str], datumi: list[str | None], novi_od: str | None) -> dict[str, str]:
    """Kad PIS nove iznose unese u istu verziju teksta (isti pis_id), njen početak pripada novim iznosima. Član koji
    poslednja izmena akta nije dirala (vidi se iz napomena ispod njega) glasio je isto i u prethodnoj verziji."""
    pre = max((d for d in datumi if d and novi_od and d < novi_od), default=None)
    po_id = {c["id"]: c for c in stari_doc["clanovi"]}
    return {i: pre for i in clanovi if pre and "samostalni_clan" not in po_id[i]
            and (b := brojevi_ispod_clana(stari_tekst, po_id[i]["broj"])) and stari_doc["verzija"] not in b}


def sa_uskladjenim_iznosima(izmene: dict, popis_: list[dict]) -> list[dict]:
    """Akti iz korpusa čiji se iznosi usklađuju, a nisu među izmenjenim aktima ovog praćenja."""
    vec = {a["guid"] for v in ("novi", "izmenjeni", "uklonjeni") for a in izmene[v]}
    u_popisu = {r["guid"]: r for r in popis_ if r["guid"]}
    return [{"kljuc": g, "guid": g, "naziv": r["naziv"], "vrsta": pis.vrsta_akta(r["vrsta"]), "brojevi": []}
            for v in podz.korpus().values()
            if (g := v["pis_guid"]) and g not in vec and (r := u_popisu.get(g)) and (p := v["putanja"] / "izvorni.txt").exists()
            and iznosi_se_uskladjuju(p.read_text(encoding="utf-8"))]


# --------------------------------------------------------------------------- mreža

def _klijent(kes: Path) -> Klijent:
    return Klijent(kes, log=pis.log)


def provera(kes: Path) -> int:
    k = _klijent(kes)
    o = k.zahtev("GET", pis.REG + "latestActs", kes=False)
    if o.status != 200:
        raise pis.NeocekivanOdgovor(f"latestActs: HTTP {o.status}")
    obradjen = najnoviji_broj(pis.ucitaj_jsonl(POPIS))
    svi = [b for a in o.json() for b in brojevi(a["name"].rsplit(":", 1)[-1].split(","))]
    if not svi:  # viđeno posle prekida rada PIS-a (28. 12. 2026); prazna lista ne znači da nema novog broja
        print(f"PIS je vratio praznu listu poslednjih akata, pa nije poznato ima li novog broja; korpus je obrađen "
              f"zaključno sa {obradjen}. Pokreni `popis`: poredi ceo registar.")
        return 3
    najnoviji = max(svi, key=kljuc_broja)
    print(f"najnoviji broj u registru PIS-a: {najnoviji}; korpus je obrađen zaključno sa {obradjen}")
    return 10 if kljuc_broja(najnoviji) > kljuc_broja(obradjen) else 0


def popis(kes: Path) -> dict:
    izlaz = kes / "registar"
    stari_registar, pis.REGISTAR = pis.REGISTAR, izlaz  # pis.popis upisuje u REGISTAR/pis/
    try:
        novi = pis.popis(_klijent(kes))
    finally:
        pis.REGISTAR = stari_registar
    stari = pis.ucitaj_jsonl(POPIS)
    if len(novi) < NAJMANJI_UDEO * len(stari):
        raise SystemExit(f"svež popis ima {len(novi)} unosa, a stari {len(stari)}: verovatno nepotpun odgovor, ne nastavljam")
    izmene = uporedi_popise(stari, novi)
    izmene["iznosi"] = sa_uskladjenim_iznosima(izmene, novi)
    pis.upisi_atomicno(kes / "izmene.json", json.dumps(izmene, ensure_ascii=False, indent=1) + "\n")
    print(f"od broja {najnoviji_broj(stari)} do {najnoviji_broj(novi)}: "
          + ", ".join(f"{k} {len(v)}" for k, v in izmene.items()))
    return izmene


def preuzmi(kes: Path) -> None:
    izmene = json.loads((kes / "izmene.json").read_text(encoding="utf-8"))
    redovi = {r["guid"]: r for r in pis.izaberi(pis.ucitaj_jsonl(kes / "registar" / "pis" / "popis.jsonl"), ["sve"])}
    k = _klijent(kes)
    detalji, greske = [], []
    trazeni = [a for v in ("izmenjeni", "novi", "iznosi") for a in izmene.get(v, []) if a["guid"]]
    for i, a in enumerate(trazeni, 1):
        try:
            detalji.append(pis.detalji_akta(k, redovi[a["guid"]], kes))
        except SajtNedostupan:
            raise
        except Exception as e:  # jedan loš akt ne zaustavlja praćenje: čeka sledeće
            greske.append({"guid": a["guid"], "naziv": a["naziv"], "greska": repr(e)})
            pis.log(f"  ! {a['naziv'][:70]}: {e!r}")
        if i % 10 == 0 or i == len(trazeni):
            pis.log(f"  {i}/{len(trazeni)} akata, grešaka {len(greske)}")
    pis.upisi_atomicno(kes / "detalji.jsonl", pis.jsonl(detalji))
    pis.upisi_atomicno(kes / "greske.jsonl", pis.jsonl(greske))


# --------------------------------------------------------------------------- registar

def vremenska_linija(d: dict, stari_pis_id, stara_verzija: str, nova_verzija: str) -> list[dict]:
    """[{verzija, vazi_od}] od stare do nove verzije iz istorije verzija akta u PIS-u (`GetLawActTimeline`).
    Verzija se zove po poslednjem glasniku u svom nazivu; ako jedan glasnik ima više verzija (postupna
    primena), važi prvi datum. Datum ne sme da ide unazad."""
    nazivi = {str(p["pis_id"]): p.get("naziv") or "" for p in d.get("prethodne_verzije") or []}
    tekuci = str(d["izvori"]["pis"]["id"])
    linija, poceo = [], False
    for v in d.get("verzije") or []:
        pid = str(v["pis_id"])
        br = brojevi(nazivi.get(pid, "").rsplit(":", 1)[-1].split(","))
        naziv = nova_verzija if pid == tekuci else (br[-1] if br else None)
        if pid == str(stari_pis_id) or naziv == stara_verzija:
            poceo, naziv = True, stara_verzija
        if not poceo or naziv is None:
            continue
        if any(x["verzija"] == naziv for x in linija):
            continue
        od = v.get("primena_od") or None
        if linija and od and linija[-1]["vazi_od"]:
            od = max(od, linija[-1]["vazi_od"])
        linija.append({"verzija": naziv, "vazi_od": od})
    if not linija or linija[0]["verzija"] != stara_verzija:
        linija.insert(0, {"verzija": stara_verzija, "vazi_od": None})
    if linija[-1]["verzija"] != nova_verzija:
        linija = [x for x in linija if x["verzija"] != nova_verzija] + [{"verzija": nova_verzija, "vazi_od": None}]
    return linija


def podzakonski_red(d: dict, id_: str, stari: dict | None, nazivi_pis: dict[int, str]) -> dict:
    """Detalji akta → sažet red `registar/podzakonski.jsonl` (kao `uvoz_podzakonskih.napravi_registar`)."""
    p = d["izvori"]["pis"]
    osnov = {o: n for o, n in (stari or {}).get("osnov_pis") or []}
    for v in d["veze"]:
        if v["tip"] == "osnovDonosenjaPropisa" and v["izvor"] == "reg" and v.get("pis_id"):
            osnov[v["pis_id"]] = nazivi_pis.get(v["pis_id"]) or pis.latinica((v["naziv"] or "").split(":")[0].strip())
    return {"id": id_, "naziv": d["naziv_lat"].strip(), "vrsta": d["vrsta"], "eli": d["eli"], "oblast_id": d["oblast_id"],
            "glasnik": [[g["broj"], g["uloga"]] for g in d["glasnik"]], "pis": [p["guid"], p["id"], p["verzija_guid"]],
            "osnov_pis": [[o, n] for o, n in sorted(osnov.items())]}


def slobodan_id(d: dict, zauzeti: set[str]) -> str:
    """Isti redosled kandidata kao `pis.spoji_akte`: slug, pa godina, pa broj glasnika, pa početak guid-a."""
    osnova = d["id"]
    kandidati = [osnova]
    if d["glasnik"]:
        kandidati += [f"{osnova}-{pis._godina_osnovnog(d)}", f"{osnova}-{pis.slug(d['glasnik'][0]['broj'])}"]
    kandidati.append(f"{osnova}-{pis.kljuc_akta(d)[:8]}")
    return next(x for x in kandidati if x not in zauzeti)


# --------------------------------------------------------------------------- primena

class Primena:
    def __init__(self, kes: Path, datum: str):
        self.kes, self.datum = kes, datum
        self.stari_popis = pis.ucitaj_jsonl(POPIS)
        self.novi_popis = pis.ucitaj_jsonl(kes / "registar" / "pis" / "popis.jsonl")
        self.izmene = json.loads((kes / "izmene.json").read_text(encoding="utf-8"))
        self.detalji = {d["izvori"]["pis"]["guid"]: d for d in pis.ucitaj_jsonl(kes / "detalji.jsonl")}
        self.akti = pis.ucitaj_jsonl(AKTI)
        self.podzakonski = podz.ucitaj_jsonl(podz.REGISTAR)
        self.korpus = podz.korpus()
        self.po_guidu = {v["pis_guid"]: i for i, v in self.korpus.items() if v["pis_guid"]}
        self.cekaju: dict[str, str] = {}  # guid → razlog
        self.dogadjaji: list[dict] = []

    # ---- tekst ----
    def _zapamti(self, dst: Path) -> dict[str, bytes]:
        return {f.name: f.read_bytes() for f in dst.iterdir() if f.is_file()} if dst.exists() else {}

    def _vrati(self, dst: Path, fajlovi: dict[str, bytes]) -> None:
        if dst.exists():
            shutil.rmtree(dst)
        dst.mkdir(parents=True)
        for ime, b in fajlovi.items():
            (dst / ime).write_bytes(b)

    def _uvezi(self, r: dict, zakon: bool, dopuna) -> tuple[str, list[dict], Path]:
        """Uvoz jednog akta; pilot akti (kratak id, bez `uvoz` u meta.json) zadržavaju svoj meta.json."""
        akt = self.po_guidu.get(r["izvori"]["pis"]["guid"])
        dst = self.korpus[akt]["putanja"] if akt else None
        if dst and "uvoz" not in json.loads((dst / "meta.json").read_text(encoding="utf-8")):
            return self._uvezi_pilot(r, dst)
        ishod = zak.uvezi(r, self.kes, koren=zak.ZAKONI if zakon else podz.PODZAKONSKI, dopuna=dopuna)
        if dst and ishod[2] != dst and ishod[0] != "izostavljen":
            shutil.rmtree(dst)  # akt je u PIS-u prešao u drugu oblast
        return ishod

    def _uvezi_pilot(self, r: dict, dst: Path) -> tuple[str, list[dict], Path]:
        p = r["izvori"]["pis"]
        html = (self.kes / "pis" / "tekstovi" / f"{p['guid']}.html").read_text(encoding="utf-8")
        tekst = pis_tekst.html_u_tekst(html)
        doc = ingest.parse(tekst)
        probl = [x for x in zak.problemi(doc, tekst, [g["broj"] for g in r["glasnik"]]) if x["kod"] in zak.IZOSTAVLJA_SE]
        if probl:
            return "izostavljen", probl, dst
        meta = json.loads((dst / "meta.json").read_text(encoding="utf-8"))
        datumi = zak.datumi_iz_zaglavlja(doc["uvod"])
        poznati = {g["broj"]: g for g in meta["sluzbeni_glasnik"]}
        meta["sluzbeni_glasnik"] = [poznati.get(g["broj"], {"broj": g["broj"], "opis": "izmene",
                                                             "datum_objave": datumi.get(g["broj"])}) for g in r["glasnik"]]
        meta["verzija"]["zakljucno_sa"] = r["glasnik"][-1]["broj"]
        (dst / "izvorni.txt").write_text(tekst, encoding="utf-8", newline="\n")
        meta["izvor"] |= {"url_teksta": p["tekst"], "pis_id": p["id"], "verzija_guid": p["verzija_guid"],
                          "glasnici_u_pis": [g["broj"] for g in r["glasnik"]], "preuzeto": self.datum,
                          "sha256_izvorni_txt": zak.hashlib.sha256((dst / "izvorni.txt").read_bytes()).hexdigest()}
        (dst / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        ingest.obradi(dst / "izvorni.txt", dst)
        return "cist", [], dst

    def obradi(self, r: dict, d: dict, zakon: bool, dopuna) -> dict:
        """Jedan akt koji je u korpusu ili ulazi u njega. Vraća događaj za izveštaj."""
        guid = d["izvori"]["pis"]["guid"]
        akt = self.po_guidu.get(guid)
        dog = {"guid": guid, "naziv": d["naziv_lat"].strip(), "vrsta": d["vrsta"], "verzija": d["glasnik"][-1]["broj"],
               "vazi_od": next((v["primena_od"] or None for v in d["verzije"]
                                if str(v["pis_id"]) == str(d["izvori"]["pis"]["id"])), None)}
        if not akt:
            ishod, probl, dst = self._uvezi(r, zakon, dopuna)
            dog["id"] = r["id"]
            if ishod == "izostavljen":
                return dog | {"ishod": "izostavljen", "razlog": probl[0]["opis"], "kod": probl[0]["kod"]}
            doc = json.loads((dst / "clanovi.json").read_text(encoding="utf-8"))
            return dog | {"ishod": "nov", "clanova": len(doc["clanovi"]), "dir": dst.relative_to(ROOT).as_posix(),
                          "problemi": [p["kod"] for p in probl]}
        dst = self.korpus[akt]["putanja"]
        dog |= {"id": akt, "dir": dst.relative_to(ROOT).as_posix()}
        pre = self._zapamti(dst)
        stari_doc, stari_meta = json.loads(pre["clanovi.json"]), json.loads(pre["meta.json"])
        dog["ranija_verzija"] = stari_doc["verzija"]
        ishod, probl, nov_dst = self._uvezi(r, zakon, dopuna)
        if ishod == "izostavljen":
            self._vrati(dst, pre)
            return dog | {"ishod": "ceka", "razlog": f"novi tekst ne može da se razloži: {probl[0]['opis']}"}
        if (nov_dst / "izvorni.txt").read_bytes() == pre["izvorni.txt"].replace(b"\r\n", b"\n"):
            if nov_dst != dst:
                shutil.rmtree(nov_dst)
            self._vrati(dst, pre)
            if stari_doc["verzija"] == dog["verzija"]:  # preuzet posle popisa, pa je popis bio stariji od teksta
                return dog | {"ishod": "vec-u-korpusu"}
            return dog | {"ishod": "ceka", "razlog": "prečišćeni tekst u PIS-u još nije ažuriran"}
        nov_doc = json.loads((nov_dst / "clanovi.json").read_text(encoding="utf-8"))
        if stari_doc["verzija"] == nov_doc["verzija"]:  # PIS je ispravio tekst iste verzije: nije izmena propisa
            clanovi = istorija.uporedi(stari_doc, nov_doc)
            broj = broj_uskladjivanja(pre["izvorni.txt"].decode("utf-8"), (nov_dst / "izvorni.txt").read_text(encoding="utf-8"))
            dog |= {"dir": nov_dst.relative_to(ROOT).as_posix(), "clanovi": clanovi, "problemi": [p["kod"] for p in probl]}
            if broj and any(clanovi.values()) and iznosi_se_uskladjuju(pre["izvorni.txt"].decode("utf-8")):
                od = {str(v["pis_id"]): v["primena_od"] or None for v in d["verzije"]}
                stari_id, novi_id = str(stari_meta["izvor"].get("pis_id")), str(d["izvori"]["pis"]["id"])
                isti_id, novi_od = stari_id == novi_id, od.get(novi_id)
                ist = istorija.uskladi_iznose(
                    json.loads(pre[istorija.IME]) if istorija.IME in pre else None, stari_doc, nov_doc, broj,
                    None if isti_id else od.get(stari_id), novi_od,
                    raniji_iznosi_od(pre["izvorni.txt"].decode("utf-8"), stari_doc, clanovi["izmenjen"], list(od.values()), novi_od)
                    if isti_id else None)
                istorija.upisi(nov_dst, ist)
                return dog | {"ishod": "uskladjeni-iznosi", "broj": broj}
            if istorija.IME in pre:
                (nov_dst / istorija.IME).write_bytes(pre[istorija.IME])
            return dog | {"ishod": "ispravljen-tekst"}
        linija = vremenska_linija(d, stari_meta["izvor"].get("pis_id"), stari_doc["verzija"], nov_doc["verzija"])
        stara_ist = json.loads(pre[istorija.IME]) if istorija.IME in pre else None
        ist = istorija.dopuni(stara_ist, stari_doc, nov_doc, linija)
        istorija.upisi(nov_dst, ist)
        return dog | {"ishod": "nova-verzija", "dir": nov_dst.relative_to(ROOT).as_posix(),
                      "clanovi": istorija.uporedi(stari_doc, nov_doc),
                      "medjuverzije": [x["verzija"] for x in linija[1:-1]], "problemi": [p["kod"] for p in probl]}

    # ---- ceo tok ----
    def pokreni(self) -> dict:
        shutil.copyfile(self.kes / "registar" / "pis" / "oblasti.json", REGISTAR / "pis" / "oblasti.json")
        podz._PUTEVI.clear()
        for g in pis.ucitaj_jsonl(self.kes / "greske.jsonl"):
            self.cekaju[g["guid"]] = f"preuzimanje nije uspelo: {g['greska']}"
        zakoni = [d for d in self.detalji.values() if d["vrsta"] in pis.VRSTE_ZAKONA]
        ostali = [d for d in self.detalji.values() if d["vrsta"] not in pis.VRSTE_ZAKONA]
        self._zakoni(zakoni)
        self._podzakonski(ostali)
        self._uklonjeni()
        # redovno proveravani akti čiji se iznosi nisu promenili nisu vest
        iznosi = {a["guid"] for a in self.izmene.get("iznosi", [])}
        self.dogadjaji = [d for d in self.dogadjaji if not (d["ishod"] == "vec-u-korpusu" and d["guid"] in iznosi)]
        for a in self.izmene["novi"] + self.izmene["izmenjeni"]:
            if not a["guid"]:
                self.dogadjaji.append({"ishod": "samo-pdf", "naziv": pis.latinica(a["naziv"]), "vrsta": a["vrsta"],
                                       "verzija": a["brojevi"][-1] if a["brojevi"] else None, "brojevi": a["brojevi"]})
        pis.upisi_atomicno(POPIS, pis.jsonl(spoji_popis(self.stari_popis, self.novi_popis, set(self.cekaju))))
        return self._izvestaj()

    def _zakoni(self, detalji: list[dict]) -> None:
        stari = {pis.kljuc_akta(a): a for a in self.akti}
        self.promena_pis_id: dict[int, int] = {}
        spojeni = {pis.kljuc_akta(a): a for a in pis.spoji_akte(json.loads(json.dumps(self.akti)), detalji)}
        izost = json.loads(IZOSTAVLJENI.read_text(encoding="utf-8"))
        for d in detalji:
            g = d["izvori"]["pis"]["guid"]
            r = spojeni[g]
            if d["pokrivenost"] != "tekst":
                dog = {"guid": g, "id": r["id"], "naziv": d["naziv_lat"], "vrsta": d["vrsta"],
                       "verzija": d["glasnik"][-1]["broj"], "ishod": "ceka", "razlog": "PIS još nema tekst"}
            else:
                dog = self.obradi(r, d, True, None)
            if dog["ishod"] == "ceka":
                self.cekaju[g] = dog["razlog"]
                if g in stari:
                    spojeni[g] = stari[g]
                else:
                    del spojeni[g]
            elif dog["ishod"] == "izostavljen":
                izost[r["id"]] = {"kod": dog["kod"], "opis": dog["razlog"],
                                  "medjunarodni_ugovor": r["oblast"][0].startswith("МЕЂУНАРОДНИ")}
            else:
                izost.pop(r["id"], None)
            if g in stari and spojeni.get(g) is r:
                self.promena_pis_id[stari[g]["izvori"]["pis"]["id"]] = r["izvori"]["pis"]["id"]
            self.dogadjaji.append(dog)
        pis.upisi_atomicno(AKTI, pis.jsonl(spojeni.values()))
        pis.upisi_atomicno(IZOSTAVLJENI, json.dumps(dict(sorted(izost.items())), ensure_ascii=False, indent=1) + "\n")

    def _podzakonski(self, detalji: list[dict]) -> None:
        # nova verzija akta u PIS-u dobija nov id, a osnov donošenja pokazuje na id: prati se promena
        po_guidu = {r["pis"][0]: r for r in self.podzakonski}
        for d in detalji:
            p = d["izvori"]["pis"]
            if p["guid"] in po_guidu:
                self.promena_pis_id[po_guidu[p["guid"]]["pis"][1]] = p["id"]
        nazivi_pis = {a["izvori"]["pis"]["id"]: a["naziv_lat"] for a in pis.ucitaj_jsonl(AKTI) if a["izvori"]["pis"].get("id")}
        korpus = podz.korpus()  # sa zakonima ovog praćenja
        zauzeti = {r["id"] for r in self.podzakonski} | set(korpus) | {a["id"] for a in pis.ucitaj_jsonl(AKTI)}
        novi_redovi: dict[str, dict] = {}
        for d in detalji:
            g = d["izvori"]["pis"]["guid"]
            stari = po_guidu.get(g)
            if d["pokrivenost"] != "tekst":
                self.cekaju[g] = "PIS još nema tekst"
                self.dogadjaji.append({"guid": g, "naziv": d["naziv_lat"], "vrsta": d["vrsta"], "ishod": "ceka",
                                       "verzija": d["glasnik"][-1]["broj"], "razlog": self.cekaju[g]})
                continue
            id_ = stari["id"] if stari else slobodan_id(d, zauzeti)
            zauzeti.add(id_)
            novi_redovi[g] = podzakonski_red(d, id_, stari, nazivi_pis)
        svi = {**po_guidu, **novi_redovi}
        for r in svi.values():
            r["osnov_pis"] = [[self.promena_pis_id.get(o, o), n] for o, n in r["osnov_pis"]]

        # osnov iz uvoda samo za obrađene akte; ostali su nepromenjeni
        nazivi = podz.nazivi_za_uvod(korpus)
        osnovi = json.loads(podz.OSNOVI.read_text(encoding="utf-8"))
        uvodi = osnovi["akti"]
        for g, r in novi_redovi.items():
            html = (self.kes / "pis" / "tekstovi" / f"{g}.html").read_text(encoding="utf-8")
            o = podz.osnov_iz_uvoda(podz.uvod_iz_teksta(pis.latinica(pis_tekst.html_u_tekst(html))), nazivi)
            uvodi.pop(r["id"], None)
            if o:
                uvodi[r["id"]] = [[x["akt"], x["clanovi"]] for x in o]

        uvoz = json.loads(podz.UVOZ.read_text(encoding="utf-8"))
        dopuna = podz.dopuna_meta(korpus, nazivi)
        for g, red in novi_redovi.items():
            d = self.detalji[g]
            r = podz.raspakuj(red)
            osnov = podz.osnov_u_korpusu(r, korpus, uvodi)
            dog = self.obradi(r, d, False, dopuna)
            self.dogadjaji.append(dog)
            if dog["ishod"] == "ceka":
                self.cekaju[g] = dog["razlog"]
                if g in po_guidu:
                    svi[g] = po_guidu[g]
                else:
                    del svi[g]
                continue
            unos = {"ishod": "izostavljen" if dog["ishod"] == "izostavljen" else "uvezen", "vrsta": d["vrsta"], "osnov": osnov}
            unos |= ({"kod": dog["kod"], "opis": dog["razlog"]} if dog["ishod"] == "izostavljen" else {"direktorijum": dog["dir"]})
            uvoz[red["id"]] = unos
        redovi = sorted(svi.values(), key=lambda r: r["id"])
        postoje = {r["id"] for r in redovi}
        osnovi["akti"] = {i: v for i, v in sorted(uvodi.items()) if i in postoje}
        pis.upisi_atomicno(podz.REGISTAR, pis.jsonl(redovi))
        pis.upisi_atomicno(podz.OSNOVI, json.dumps(osnovi, ensure_ascii=False, indent=0) + "\n")
        pis.upisi_atomicno(podz.UVOZ, json.dumps(dict(sorted(uvoz.items())), ensure_ascii=False, indent=1) + "\n")

    def _uklonjeni(self) -> None:
        # nov propis istog naziva (npr. nov Pravilnik umesto starog) objašnjava zašto je akt nestao
        novi = {(a["vrsta"], ingest.u_latinicu(a["naziv"]).lower()): a for a in self.izmene["novi"]}
        for a in self.izmene["uklonjeni"]:
            akt = self.po_guidu.get(a["guid"]) if a["guid"] else None
            if akt:
                p = self.korpus[akt]["putanja"] / "meta.json"
                meta = json.loads(p.read_text(encoding="utf-8"))
                meta["status"] = NIJE_U_REGISTRU
                p.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            self.dogadjaji.append({"ishod": "uklonjen", "guid": a["guid"], "id": akt, "naziv": pis.latinica(a["naziv"]),
                                   "vrsta": a["vrsta"], "verzija": a["brojevi"][-1] if a["brojevi"] else None,
                                   "zamenio": (n["brojevi"] or [None])[-1] if (n := novi.get(
                                       (a["vrsta"], ingest.u_latinicu(a["naziv"]).lower()))) else None})

    def _izvestaj(self) -> dict:
        iz = {"datum": self.datum, "od_broja": najnoviji_broj(self.stari_popis),
              "do_broja": najnoviji_broj(self.novi_popis),
              "zbir": dict(sorted(Counter(d["ishod"] for d in self.dogadjaji).items())),
              "dogadjaji": sorted(self.dogadjaji, key=lambda d: (d["ishod"], d["vrsta"], d["naziv"]))}
        IZVESTAJI.mkdir(exist_ok=True)
        pis.upisi_atomicno(IZVESTAJI / f"{self.datum}.json", json.dumps(iz, ensure_ascii=False, indent=1) + "\n")
        pis.upisi_atomicno(IZVESTAJI / f"{self.datum}.md", izvestaj_md(iz))
        return iz


def _clanovi(ids: list[str], akt: str) -> str:
    def kratko(i: str) -> str:
        return re.sub(r"^izm-(\d+)-(\d{4})/cl-(.+)$", r"\3 (sam. \1/\2)", i.removeprefix(akt + "/")).removeprefix("cl-")
    return ", ".join(map(kratko, ids[:25])) + (f" i još {len(ids) - 25}" if len(ids) > 25 else "")


NASLOVI = [("nova-verzija", "Nove verzije akata u korpusu"), ("nov", "Novi akti u korpusu"),
           ("uskladjeni-iznosi", "Usklađeni iznosi (ista verzija akta)"),
           ("ceka", "Čekaju sledeće praćenje"), ("uklonjen", "Nestali iz registra važećih propisa (proveriti)"),
           ("izostavljen", "Akti bez podele na članove (samo u registru)"),
           ("ispravljen-tekst", "Ispravljen tekst iste verzije"), ("vec-u-korpusu", "Već obrađeni"),
           ("samo-pdf", "Samo u PDF-u (nisu preuzeti)")]


def izvestaj_md(iz: dict) -> str:
    po = defaultdict(list)
    for d in iz["dogadjaji"]:
        po[d["ishod"]].append(d)
    out = [f"# Praćenje Sl. glasnika RS, {iz['datum']}", "",
           f"Korpus je bio obrađen zaključno sa brojem {iz['od_broja']}, a sada je sa brojem {iz['do_broja']}.", ""]
    for kod, naslov in NASLOVI:
        if not po[kod]:
            continue
        out += [f"## {naslov} ({len(po[kod])})", ""]
        for d in po[kod]:
            red = f"- **{d['naziv']}** ({d['verzija'] or 'bez broja'})"
            if kod == "nova-verzija":
                c = d["clanovi"]
                delovi = [f"{ime}: {_clanovi(c[k], d['id'])}" for k, ime in
                          (("izmenjen", "izmenjeni čl."), ("dodat", "dodati čl."), ("brisan", "izostavljeni čl.")) if c[k]]
                red += f": {d['ranija_verzija']} → {d['verzija']}, primena od {d['vazi_od'] or 'nepoznatog dana'}; " + \
                       ("; ".join(delovi) or "tekst članova je isti")
                if d["medjuverzije"]:
                    red += f"; tekst međuverzije nije dostupan ({', '.join(d['medjuverzije'])})"
            elif kod == "uskladjeni-iznosi":
                red += f": iznosi iz broja {d['broj']}, primena od {d['vazi_od'] or 'nepoznatog dana'}; čl. {_clanovi(d['clanovi']['izmenjen'], d['id'])}"
            elif kod == "ispravljen-tekst":
                red += f": čl. {_clanovi(d['clanovi']['izmenjen'], d['id'])}" if d["clanovi"]["izmenjen"] else ": samo zaglavlje i napomene"
            elif kod == "nov":
                red += f": {d['clanova']} članova, primena od {d['vazi_od'] or 'nepoznatog dana'}"
            elif d.get("razlog"):
                red += f": {d['razlog']}"
            elif kod == "uklonjen":
                red += (f": zamenio ga je nov akt istog naziva ({d['zamenio']})" if d.get("zamenio") else ": razlog nije poznat") \
                    + ("; u korpusu, označen" if d["id"] else "; nije u korpusu")
            if d.get("problemi"):
                red += f" (oznake: {', '.join(d['problemi'])})"
            out.append(red)
        out.append("")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("komanda", choices=["provera", "popis", "preuzmi", "primeni", "sve"])
    ap.add_argument("--kes", type=Path, default=Path(os.environ.get("SERBIANLAW_KES", pis.PODRAZUMEVANI_KES)))
    ap.add_argument("--datum", default=dt.date.today().isoformat(), help="dan praćenja (nastavak prekinutog posla)")
    a = ap.parse_args(argv)
    kes = a.kes / "pracenje" / a.datum
    try:
        if a.komanda == "provera":
            return provera(kes)
        if a.komanda in ("popis", "sve"):
            popis(kes)
        if a.komanda in ("preuzmi", "sve"):
            preuzmi(kes)
        if a.komanda in ("primeni", "sve"):
            iz = Primena(kes, a.datum).pokreni()
            print(f"brojevi {iz['od_broja']} → {iz['do_broja']}: "
                  + ", ".join(f"{k} {v}" for k, v in iz["zbir"].items())
                  + f"; izveštaj: registar/pracenje/{a.datum}.md")
            # koja je izmena poslednja menjala svaki član: oznake sa istih strana
            izmene_clanova.azuriraj(kes / "pis" / "tekstovi")
    except SajtNedostupan as e:
        print(f"STOP: {e}. Pokreni ponovo sa --datum {a.datum}; nastavlja se iz keša.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
