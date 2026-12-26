#!/usr/bin/env python3
"""Uvoz podzakonskih akata (uredbe, pravilnici, odluke …) iz lokalnog PIS keša u korpus (talas 3).

Dve komande, obe bez mrežnih zahteva:

  registar   iz punog lokalnog registra (`pis.py detalji --vrste sve` → akti.jsonl, ~56 MB, van git-a)
             pravi `registar/podzakonski.jsonl`: jedan red po podzakonskom aktu, bez istorije veza,
             sa osnovom donošenja iz PIS-a (`osnov_pis`). To je spisak onoga što treba pokriti.
  uvezi      uvozi izabrane akte u `propisi/podzakonski/<oblast>/<id>/` istim tokom kao
             `uvoz_zakona.py` (izvorni.txt → ingest → clanovi.json + tekst.md) i dopunjuje meta.json:
               * `donosilac` iz uvoda akta („Vlada donosi“, „Ministar finansija donosi“);
               * `polozaj`: konstruktor `Polozaj` iz `lean/SerbianLaw/Osnove/Akt.lean`
                 (uredba, odlukaVlade, pravilnik, opstiAktRegulatora) ili null kad položaj nije
                 pouzdano poznat (tada je akt hijerarhijski neuporediv, kao u Lean modelu);
               * `osnov_donosenja`: zakoni (i drugi viši akti) na osnovu kojih je akt donet, sa
                 članovima iz uvoda („Na osnovu člana 141. stav 2. Carinskog zakona …“).
             Ishod po aktu ide u `registar/podzakonski-uvoz.json` (uvezen / izostavljen sa razlogom),
             a `proveri_korpus.py` traži da se taj spisak i `propisi/podzakonski/` slažu.

Upotreba:
    python alati/uvoz_podzakonskih.py registar --iz <pun registar: akti.jsonl iz `pis.py detalji --vrste sve`>
    python alati/uvoz_podzakonskih.py uvezi --osnov carinski-zakon --osnov zakon-o-javnim-nabavkama
    python alati/uvoz_podzakonskih.py uvezi --samo uredba-o-carinskim-povlasticama
    python alati/uvoz_podzakonskih.py uvezi --oblast javni-prihodi --vrste uredba,pravilnik --novi
    python alati/uvoz_podzakonskih.py osnovi              # osnov iz uvoda svih akata u kešu
    python alati/uvoz_podzakonskih.py redosled            # predlog redosleda talasa 3 (po zakonu)

Akti bez podele na članove (odluke sa tačkama 1, 2 … ili I, II …, uputstva, objave) dele se na tačke
ili odeljke (`alati/bez_clanova.py`). Izostaju samo akti bez teksta u PIS-u (`nema_clanova`: objavljen je PDF).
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
sys.path.insert(0, str(ROOT / "alati" / "izvori"))
import uvoz_zakona  # noqa: E402
from pis import latinica  # noqa: E402

PODZAKONSKI = ROOT / "propisi" / "podzakonski"
REGISTAR = ROOT / "registar" / "podzakonski.jsonl"
UVOZ = ROOT / "registar" / "podzakonski-uvoz.json"
OSNOVI = ROOT / "registar" / "podzakonski-osnov.json"
MAX_REDOVA_UVODA = 40
VRSTE_ZAKONA = {"ustav", "ustavni_zakon", "zakon", "zakonik"}


def je_zakon(vrsta: str) -> bool:
    """I vrste koje je PIS slug-ovao iz pogrešno napisanog naziva („carinski-zakon“, „krivicni-zakonik“)."""
    return vrsta in VRSTE_ZAKONA or re.search(r"(?:^|-)zakon(?:ik)?$", vrsta) is not None

# --------------------------------------------------------------------------- hijerarhija

# Položaj (konstruktor `Polozaj` u Lean-u) i parcijalni poredak `Polozaj.visiOd` za republičke akte.
# Ogledalo lean/SerbianLaw/Osnove/Akt.lean; test `testovi/test_podzakonski.py` proverava da se slažu.
POLOZAJI = ("ustav", "potvrdjeniMedjunarodniUgovor", "zakon", "odlukaNS", "uredba", "odlukaVlade",
            "pravilnik", "opstiAktRegulatora")
_ISPOD_ZAKONA = ("uredba", "odlukaVlade", "pravilnik", "opstiAktRegulatora")


def visi_od(a: str | None, b: str | None) -> bool:
    """`Polozaj.visiOd` za republičke položaje; None (nepoznat položaj) nije uporediv ni sa čim."""
    if a is None or b is None or a == b:
        return False
    if a == "ustav":
        return True
    if a == "potvrdjeniMedjunarodniUgovor":
        return b != "ustav"
    if a == "zakon":
        return b in _ISPOD_ZAKONA
    return a == "uredba" and b == "pravilnik"


def polozaj_zakona(vrsta: str) -> str | None:
    return {"ustav": "ustav", "ustavni_zakon": "zakon", "zakon": "zakon", "zakonik": "zakon"}.get(vrsta)


# Donosioci čiji su opšti akti na nivou pravilnika (organi državne uprave: ministar, organ uprave u
# sastavu ministarstva, posebna organizacija; Zakon o državnoj upravi čl. 15–17) ili regulatora.
_ORGAN_UPRAVE_RE = re.compile(
    r"^(?:Ministar|Ministarstvo|Direktor (?:Uprave|Republičkog|Poreske|Nacionalne akademije za javnu upravu)|Uprava |Kancelarija za javne nabavke"
    r"|Republički (?:zavod|sekretarijat|geodetski)|Republička direkcija|Direkcija )")
_REGULATOR_RE = re.compile(
    r"^(?:Savet )?(?:Narodna banka Srbije|Guverner|Izvršni odbor Narodne banke|Savet guvernera|Agencija za energetiku"
    r"|Regulatorno telo za elektronske medije|Regulatorno telo za elektronske komunikacije"
    r"|Regulatornog tela za elektronske (?:medije|komunikacije)"
    r"|Komisija za hartije od vrednosti|Komisija za zaštitu konkurencije)")
_VRSTE_PRAVILNIKA = {"pravilnik", "naredba", "uputstvo", "kodeks"}


def polozaj_akta(vrsta: str, eli: str | None, donosilac: str | None) -> str | None:
    """Položaj podzakonskog akta u hijerarhiji, samo kad je pouzdan (inače None = neuporediv)."""
    d = (eli or "").split("/")
    organ = d[4] if len(d) > 4 else ""
    if organ == "vlada" or (donosilac or "").startswith("Vlada"):
        return {"uredba": "uredba", "odluka": "odlukaVlade"}.get(vrsta)
    if organ == "narodnabanka" or _REGULATOR_RE.match(donosilac or ""):
        return "opstiAktRegulatora" if vrsta in _VRSTE_PRAVILNIKA | {"odluka"} else None
    if vrsta in _VRSTE_PRAVILNIKA and _ORGAN_UPRAVE_RE.match(donosilac or ""):
        return "pravilnik"
    return None


# --------------------------------------------------------------------------- uvod akta

_DONOSI_RE = re.compile(r"^(?P<d>[A-ZČĆŠŽĐ].{2,300}?)[\s,]+(?:sporazumno\s+)?(?:donosi|donose|donela je|doneo je"
                        r"|doneli su|je donela|je doneo|usvaja|objavljuje|utvrđuje|propisuje)[.:]?$")
# dodatak posle naziva donosioca: „…, na 5. sednici održanoj …“, „…, uz saglasnost …“, „…, koji je na osnovu …“
_DODATAK_DONOSIOCA_RE = re.compile(r",?\s+(?:na\s+(?:[\w.\-]+\s+){0,4}?sednic|uz saglasnost|koj[ia] je|kojom je"
                                   r"|sporazumno).*$")


def donosilac(uvod: list[str]) -> str | None:
    """„Ministar finansija donosi“ → „Ministar finansija“ (prvi takav red uvoda; red koji se završava
    zarezom spaja se sa sledećim: „Komisija …, na 5. sednici …,“ / „donosi“)."""
    redovi = [b.strip() for b in uvod]
    for i, b in enumerate(redovi):
        if b.startswith(("Na osnovu", "U skladu sa")):
            continue
        kandidati = [b] + ([b + " " + redovi[i + 1]] if b.endswith(",") and i + 1 < len(redovi) else [])
        for k in kandidati:
            m = _DONOSI_RE.match(k)
            if m:
                return _DODATAK_DONOSIOCA_RE.sub("", m.group("d")).strip(" ,")
    return None


def genitivi(naziv: str) -> list[str]:
    """Oblici naziva zakona u genitivu, kako se navode u uvodu („na osnovu člana N …“)."""
    reci = naziv.split()
    if not reci:
        return []
    out = []
    prva = reci[0].lower()
    if prva in ("zakon", "zakonik"):
        out.append(f"{reci[0]}a {' '.join(reci[1:])}".strip())
    elif prva == "ustav":
        out.append("Ustava" + (" " + " ".join(reci[1:]) if len(reci) > 1 else ""))
    elif len(reci) > 1 and reci[1].lower() in ("zakon", "zakonik") and prva.endswith("i"):
        # „Carinski zakon“ → „Carinskog zakona“, „Krivični zakonik“ → „Krivičnog zakonika“
        out.append(f"{reci[0][:-1]}og {reci[1]}a {' '.join(reci[2:])}".strip())
    elif prva in ("uredba", "odluka"):
        out.append(f"{reci[0][:-1]}e {' '.join(reci[1:])}".strip())
    return out


MAX_OPSEG_CLANOVA = 50  # „čl. 10–2025“ je greška u kucanju, ne 2.000 članova: krajevi ostaju, opseg se ne širi
_CLAN_RE = re.compile(
    r"\b(?:člana|članova|čl\.)\s+(\d+[a-zčćđšž]?)((?:\.?\s*(?:,|i|do|–|-)\s*\d+[a-zčćđšž]?(?![\d)]))*)")


def clanovi_iz_odlomka(t: str) -> list[str]:
    out: list[str] = []
    for m in _CLAN_RE.finditer(t):
        prvi = m.group(1)
        out.append(prvi)
        ostatak = m.group(2) or ""
        prethodni = prvi
        for sep, broj in re.findall(r"\.?\s*(,|i|do|–|-)\s*(\d+[a-zčćđšž]?)", ostatak):
            if (sep in ("do", "–", "-") and prethodni.isdigit() and broj.isdigit()
                    and 0 < int(broj) - int(prethodni) <= MAX_OPSEG_CLANOVA):
                out += [str(i) for i in range(int(prethodni) + 1, int(broj) + 1)]
            else:
                out.append(broj)
            prethodni = broj
    vidjeni, jedinstveni = set(), []
    for c in out:
        if c not in vidjeni:
            vidjeni.add(c)
            jedinstveni.append(c)
    return jedinstveni


def recenica_osnova(uvod: list[str]) -> str | None:
    """Prvi red uvoda oblika „Na osnovu … Zakona o …“, bez završnih reči o donosiocu."""
    for b in uvod:
        if re.match(r"(?i)\s*na osnovu\b", b):
            return re.sub(r"\s+", " ", b).strip(" ,")
    return None


def osnov_iz_uvoda(uvod: list[str], nazivi: dict[str, str]) -> list[dict]:
    """[{akt, clanovi}] iz rečenice „Na osnovu člana … Zakona o …“.
    `nazivi`: genitiv naziva (mala slova) → id akta u korpusu."""
    # ceo uvod do reda sa donosiocem („Vlada donosi“): zaglavlje može imati više redova pre „Na osnovu …“
    do_donosioca = []
    for b in uvod:
        if _DONOSI_RE.match(b.strip()) and not re.match(r"(?i)\s*(?:na osnovu|u skladu sa|radi)\b", b):
            break
        do_donosioca.append(b)
    recenica = " ".join(b for b in do_donosioca if re.match(r"(?i)\s*(?:na osnovu|u skladu sa|radi)\b", b))
    if not recenica:
        return []
    nizak = recenica.lower()
    pogodci = []
    for gen, akt in nazivi.items():
        if gen not in nizak:  # brzo odbacivanje: regex samo za nazive koji se javljaju
            continue
        for m in re.finditer(r"(?<![\wčćšžđ])" + re.escape(gen) + r"(?![\wčćšžđ])", nizak):
            pogodci.append((m.start(), m.end(), akt))
    # duži naziv ima prednost nad kraćim koji počinje na istom mestu ili je u njemu
    pogodci.sort(key=lambda p: (p[0], -(p[1] - p[0])))
    izabrani, kraj = [], -1
    for p in pogodci:
        if p[0] >= kraj:
            izabrani.append(p)
            kraj = p[1]
    out, od = [], 0
    for poc, kr, akt in izabrani:
        clanovi = clanovi_iz_odlomka(recenica[od:poc])
        out.append({"akt": akt, "clanovi": clanovi})
        # zagrada sa glasnikom posle naziva ne pripada sledećem zakonu
        z = re.match(r"\s*\([^()]*\)", recenica[kr:])
        od = kr + (z.end() if z else 0)
    spojeno: dict[str, dict] = {}
    for o in out:
        if o["akt"] in spojeno:
            spojeno[o["akt"]]["clanovi"] += [c for c in o["clanovi"] if c not in spojeno[o["akt"]]["clanovi"]]
        else:
            spojeno[o["akt"]] = o
    return list(spojeno.values())


# --------------------------------------------------------------------------- korpus

def korpus() -> dict[str, dict]:
    """id → {vrsta, naziv, pis_id, polozaj, putanja} za sve akte u propisi/."""
    out = {}
    for m in sorted((ROOT / "propisi").glob("**/meta.json")):
        meta = json.loads(m.read_text(encoding="utf-8"))
        out[meta["id"]] = {"vrsta": meta["vrsta"], "naziv": meta["naziv"],
                           "pis_id": (meta.get("izvor") or {}).get("pis_id"),
                           "pis_guid": (meta.get("izvor") or {}).get("pis_guid"),
                           "polozaj": meta.get("polozaj") or polozaj_zakona(meta["vrsta"]),
                           "putanja": m.parent}
    return out


def nazivi_za_uvod(k: dict[str, dict]) -> dict[str, str]:
    out = {}
    for id_, a in k.items():
        if a["polozaj"] is None:
            continue
        for g in genitivi(a["naziv"]):
            out.setdefault(g.lower(), id_)
    # pilot: Ustav ima kratak id
    return out


# --------------------------------------------------------------------------- registar

def ucitaj_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def napravi_registar(pun: Path) -> list[dict]:
    """Podzakonski akti iz punog registra, sa osnovom donošenja iz obe strane veze u PIS-u."""
    svi = ucitaj_jsonl(pun)
    po_pis = {a["izvori"]["pis"]["id"]: a for a in svi if (a.get("izvori") or {}).get("pis", {}).get("id")}
    osnov: dict[int, dict[int, str]] = defaultdict(dict)
    for a in svi:
        pid = (a.get("izvori") or {}).get("pis", {}).get("id")
        for v in a.get("veze") or []:
            if v.get("izvor") != "reg" or not v.get("pis_id"):
                continue
            naziv = (v.get("naziv") or "").split(":")[0].strip()
            if v["tip"] == "osnovDonosenjaPropisa" and not je_zakon(a["vrsta"]):
                osnov[pid][v["pis_id"]] = naziv
            elif v["tip"] == "aktKojimaJePropisOsnovDonosenja":  # i uredba kao osnov pravilnika
                osnov[v["pis_id"]][pid] = a.get("naziv") or naziv
    out = []
    for a in svi:
        if je_zakon(a["vrsta"]) or a.get("pokrivenost") != "tekst":
            continue
        pis = (a.get("izvori") or {}).get("pis") or {}
        # sažet red (registar je u git-u): latinica, bez URL-ova koji se izvode iz guid-a i id-ja
        out.append({
            "id": a["id"], "naziv": a.get("naziv_lat") or latinica(a.get("naziv") or ""),
            "vrsta": a["vrsta"], "eli": a.get("eli"),
            "oblast_id": a.get("oblast_id"),  # putanja iz registar/pis/oblasti.json
            "glasnik": [[g["broj"], g.get("uloga")] for g in a["glasnik"]],
            "pis": [pis.get("guid"), pis.get("id"), pis.get("verzija_guid")],
            "osnov_pis": [[p, latinica(po_pis[p]["naziv"]) if p in po_pis else latinica(n)]
                          for p, n in sorted(osnov.get(pis.get("id"), {}).items())],
        })
    out.sort(key=lambda r: r["id"])
    return out


_PUTEVI: dict[int, list[str]] = {}


def put_oblasti(oblast_id: int) -> list[str]:
    """Putanja oblasti PIS registra (latinica) iz registar/pis/oblasti.json."""
    if not _PUTEVI:
        def obidji(cvorovi, put):
            for c in cvorovi:
                p = put + [re.sub(r"\s+", " ", latinica(c["name"])).strip()]
                _PUTEVI[c["id"]] = p
                obidji(c.get("children") or [], p)
        obidji(json.loads((ROOT / "registar" / "pis" / "oblasti.json").read_text(encoding="utf-8")), [])
    return _PUTEVI.get(oblast_id, ["nepoznata oblast"])


def raspakuj(r: dict) -> dict:
    """Sažet red registra → oblik koji očekuje uvoz_zakona (izvori, status, glasnik sa ulogom).
    U registru su samo akti sa HTML tekstom u PIS-u."""
    guid, pid, vguid = r["pis"]
    return {**r, "naziv_lat": r["naziv"], "status": "važeći", "oblast": put_oblasti(r["oblast_id"]),
            "pokrivenost": "tekst",
            "glasnik": [{"broj": b, "uloga": u} for b, u in r["glasnik"]],
            "osnov_pis": [{"pis_id": p, "naziv": n} for p, n in r["osnov_pis"]],
            "izvori": {"pis": {"guid": guid, "id": pid, "verzija_guid": vguid,
                               "url": f"https://www.pravno-informacioni-sistem.rs/reg/viewAct/{guid}",
                               "tekst": f"https://reg.pravno-informacioni-sistem.rs/api/viewAct/{guid}?lawActId={pid}"}}}


def osnov_u_korpusu(r: dict, k: dict[str, dict], uvodi: dict[str, list] | None = None) -> list[str]:
    """Akti iz korpusa na osnovu kojih je `r` donet: PIS veza, pa uvod akta (`osnovi`), bez ponavljanja."""
    po_pis = _po_pis(k)
    iz_pis = [po_pis[o["pis_id"]] for o in r.get("osnov_pis") or [] if o["pis_id"] in po_pis]
    iz_uvoda = [akt for akt, _ in (uvodi or {}).get(r["id"], []) if akt in k]
    return list(dict.fromkeys(iz_pis + iz_uvoda))


_PO_PIS: list = [None, {}]  # poslednji korpus i njegova mapa pis_id → id


def _po_pis(k: dict[str, dict]) -> dict:
    if _PO_PIS[0] is not k:
        _PO_PIS[:] = [k, {a["pis_id"]: i for i, a in k.items() if a["pis_id"]}]
    return _PO_PIS[1]


def ucitaj_osnove() -> dict[str, list]:
    """registar/podzakonski-osnov.json: id → [[akt, [članovi]], …] iz uvoda (komanda `osnovi`)."""
    return json.loads(OSNOVI.read_text(encoding="utf-8"))["akti"] if OSNOVI.exists() else {}


def uvod_iz_teksta(tekst: str) -> list[str]:
    """Redovi pre prvog člana (ili prvih MAX_REDOVA_UVODA kod akata bez članova)."""
    redovi = [b.strip() for b in tekst.splitlines() if b.strip()]
    for i, b in enumerate(redovi[:MAX_REDOVA_UVODA]):
        if re.match(r"^Član\s+\d", b):
            return redovi[:i]
    return redovi[:MAX_REDOVA_UVODA]


def osnovi(reg: list[dict], k: dict[str, dict], kes: Path) -> dict:
    """Osnov donošenja iz uvoda svih podzakonskih akata sa tekstom u kešu (PIS ga beleži za manje od pola)."""
    nazivi = nazivi_za_uvod(k)
    akti, zbir = {}, Counter()
    for r in reg:
        if r.get("pokrivenost") != "tekst":
            continue
        html = kes / "pis" / "tekstovi" / f"{r['izvori']['pis']['guid']}.html"
        if not html.exists():
            zbir["nema_kesa"] += 1
            continue
        zbir["procitano"] += 1
        o = osnov_iz_uvoda(uvod_iz_teksta(latinica(uvoz_zakona.html_u_tekst(html.read_text(encoding="utf-8")))), nazivi)
        if not o:
            continue
        akti[r["id"]] = [[x["akt"], x["clanovi"]] for x in o]
        zbir["sa_osnovom_iz_uvoda"] += 1
        pis = set(osnov_u_korpusu(r, k))
        if not pis:
            zbir["novi_osnov_bez_pis"] += 1
        elif not pis & {x["akt"] for x in o}:
            zbir["razlicito_od_pis"] += 1
    return {"opis": "Osnov donošenja iz uvoda akta („Na osnovu člana … Zakona o …“), samo akti iz korpusa; "
                    "pravi alati/uvoz_podzakonskih.py osnovi",
            "zbir": dict(sorted(zbir.items())), "akti": dict(sorted(akti.items()))}


def redosled(reg: list[dict], k: dict[str, dict], uvodi: dict[str, list] | None = None) -> list[tuple[str, int, Counter]]:
    """Zakoni iz korpusa po broju podzakonskih akata sa tekstom koji su doneti na osnovu njih."""
    po_zakonu: dict[str, Counter] = defaultdict(Counter)
    for r in reg:
        if r.get("pokrivenost") != "tekst":
            continue
        for z in set(osnov_u_korpusu(r, k, uvodi)):
            po_zakonu[z][r["vrsta"]] += 1
    return sorted(((z, sum(c.values()), c) for z, c in po_zakonu.items()), key=lambda x: (-x[1], x[0]))


# --------------------------------------------------------------------------- uvoz

def dopuna_meta(k: dict[str, dict], nazivi: dict[str, str]):
    def dopuni(meta: dict, r: dict, doc: dict) -> dict:
        uvod = doc["uvod"]
        d = donosilac(uvod)
        # bez samog akta: uvod prečišćenog teksta ili izmene navodi i naziv akta
        iz_uvoda = {o["akt"]: o["clanovi"] for o in osnov_iz_uvoda(uvod, nazivi) if o["akt"] != meta["id"]}
        iz_pis = osnov_u_korpusu(r, k)
        polozaj = polozaj_akta(r["vrsta"], r.get("eli"), d)
        # uvod i PIS navode i akte istog ili nižeg ranga („u skladu sa Pravilnikom o metodologiji …“): to nije
        # osnov donošenja (lex superior), pa se samo beleži u `uvoz.pominje_akte_istog_ili_nizeg_ranga`
        pominje = sorted(a for a in set(iz_uvoda) | set(iz_pis) if polozaj and k[a]["polozaj"]
                         and not visi_od(k[a]["polozaj"], polozaj))
        iz_uvoda = {a: c for a, c in iz_uvoda.items() if a not in pominje}
        iz_pis = [a for a in iz_pis if a not in pominje]
        osnov = []
        for akt in list(dict.fromkeys(iz_pis + list(iz_uvoda))):
            izvor = (["pis"] if akt in iz_pis else []) + (["uvod"] if akt in iz_uvoda else [])
            osnov.append({"akt": akt, "clanovi": iz_uvoda.get(akt, []), "izvor": izvor})
        van = [{"akt": None, "naziv": o["naziv"], "pis_id": o["pis_id"], "clanovi": [], "izvor": ["pis"]}
               for o in r.get("osnov_pis") or [] if o["pis_id"] not in _po_pis(k)]
        if not osnov and not van and (recenica := recenica_osnova(uvod)):
            # stariji akt čiji zakon više nije u registru („Zakon o unutrašnjim poslovima“, 44/91): osnov kao tekst
            van = [{"akt": None, "naziv": recenica, "pis_id": None, "clanovi": [], "izvor": ["uvod"]}]
        nova = {}
        for kljuc, v in meta.items():
            if kljuc in ("polozaj", "osnov_donosenja"):  # ponovni prolaz (`dopuni`): računaju se iznova
                continue
            nova[kljuc] = v
            if kljuc == "donosilac":
                nova["donosilac"] = d
                nova["polozaj"] = polozaj
                nova["osnov_donosenja"] = osnov + van
        nova["uvoz"] = {**meta["uvoz"], "alat": "alati/uvoz_podzakonskih.py",
                        "izvor_metapodataka": "registar/podzakonski.jsonl",
                        "osnov_donosenja_iz": "PIS veze (osnov donošenja) i uvod akta („Na osnovu člana …“)",
                        "nedostaje": [n for n in meta["uvoz"]["nedostaje"] if n != "donosilac" or d is None]
                                     + (["donosilac"] if d is None and "donosilac" not in meta["uvoz"]["nedostaje"]
                                        else [])}
        nova["uvoz"].pop("pominje_akte_istog_ili_nizeg_ranga", None)
        if pominje:
            nova["uvoz"]["pominje_akte_istog_ili_nizeg_ranga"] = pominje
        if nova["polozaj"] is None:
            nova.setdefault("problem", []).append(
                {"kod": "polozaj_nepoznat", "opis": "položaj u hijerarhiji nije pouzdano određen (neuporediv)"})
        if not nova["osnov_donosenja"]:
            nova.setdefault("problem", []).append(
                {"kod": "osnov_nepoznat", "opis": "ni PIS ni uvod akta ne navode osnov donošenja"})
        return nova
    return dopuni


def uvezi(a) -> int:
    reg = [raspakuj(r) for r in ucitaj_jsonl(REGISTAR)]
    k = korpus()
    nazivi = nazivi_za_uvod(k)
    u_korpusu = {v["pis_guid"] for v in k.values()} | set(k)
    izbor = [r for r in reg if r.get("pokrivenost") == "tekst"]
    if a.samo:
        izbor = [r for r in izbor if r["id"] in a.samo]
    uvodi = ucitaj_osnove()
    if a.osnov:
        nepoznati = sorted(set(a.osnov) - set(k))
        if nepoznati:
            print(f"nema u korpusu: {', '.join(nepoznati)}", file=sys.stderr)
            return 2
        izbor = [r for r in izbor if set(osnov_u_korpusu(r, k, uvodi)) & set(a.osnov)]
    if a.oblast:
        izbor = [r for r in izbor if uvoz_zakona.oblast_slug(r) in a.oblast]
    if a.vrste:
        izbor = [r for r in izbor if r["vrsta"] in a.vrste]
    if not (a.samo or a.osnov or a.oblast):
        print("izaberi akte: --osnov <zakon>, --oblast <direktorijum> ili --samo <id>", file=sys.stderr)
        return 2
    ishodi = json.loads(UVOZ.read_text(encoding="utf-8")) if UVOZ.exists() else {}
    if a.novi:  # već obrađeni akti (i oni iz praćenja glasnika, noviji od keša) se ne diraju
        izbor = [r for r in izbor if r["id"] not in ishodi]
    dopuni = dopuna_meta(k, nazivi)
    zbir = Counter()
    for r in sorted(izbor, key=lambda r: r["id"]):
        if r["id"] in u_korpusu and r["id"] not in ishodi:
            print(f"  preskačem {r['id']}: id je već u korpusu", file=sys.stderr)
            continue
        ishod, probl, dst = uvoz_zakona.uvezi(r, a.kes, koren=PODZAKONSKI, dopuna=dopuni)
        zbir[ishod] += 1
        unos = {"ishod": "izostavljen" if ishod == "izostavljen" else "uvezen", "vrsta": r["vrsta"],
                "osnov": osnov_u_korpusu(r, k, uvodi)}
        if ishod == "izostavljen":
            unos |= {"kod": probl[0]["kod"], "opis": probl[0]["opis"]}
        else:
            unos["direktorijum"] = dst.relative_to(ROOT).as_posix()
            meta = json.loads((dst / "meta.json").read_text(encoding="utf-8"))
            for p in meta.get("problem", []):
                zbir["problem:" + p["kod"]] += 1
        ishodi[r["id"]] = unos
        print(f"  {unos['ishod']:11} {r['vrsta']:10} {r['id']}" + (f" ({unos['kod']})" if "kod" in unos else ""))
    UVOZ.write_text(json.dumps(dict(sorted(ishodi.items())), ensure_ascii=False, indent=1) + "\n",
                    encoding="utf-8", newline="\n")
    print(", ".join(f"{k}: {v}" for k, v in sorted(zbir.items())))
    return 0


def dopuni_postojece() -> Counter:
    """Ponovo računa donosioca, položaj i osnov donošenja za već uvezene akte iz njihovog izvorni.txt
    (bez keša): posle izmene pravila u ovom alatu."""
    reg = {r["id"]: raspakuj(r) for r in ucitaj_jsonl(REGISTAR)}
    k = korpus()
    dopuni = dopuna_meta(k, nazivi_za_uvod(k))
    zbir = Counter()
    for id_, u in json.loads(UVOZ.read_text(encoding="utf-8")).items():
        if u["ishod"] != "uvezen":
            continue
        dst = ROOT / u["direktorijum"]
        mp = dst / "meta.json"
        meta = json.loads(mp.read_text(encoding="utf-8"))
        doc = uvoz_zakona.ingest.parse((dst / "izvorni.txt").read_text(encoding="utf-8"), podzakonski=True)
        stara = json.loads(json.dumps(meta))
        meta["problem"] = [p for p in meta.get("problem", []) if p["kod"] not in ("polozaj_nepoznat", "osnov_nepoznat")]
        if not meta["problem"]:
            del meta["problem"]
        nova = dopuni(meta, reg[id_], doc)
        if "problem" in nova:  # problem ostaje na kraju, kao pri uvozu
            nova["problem"] = nova.pop("problem")
        if nova != stara:
            mp.write_text(json.dumps(nova, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
            zbir["izmenjeno"] += 1
        zbir["polozaj:" + str(nova["polozaj"])] += 1
    return zbir


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="komanda", required=True)
    r = sub.add_parser("registar", help="registar/podzakonski.jsonl iz punog lokalnog registra")
    r.add_argument("--iz", type=Path, required=True, help="pun akti.jsonl (pis.py detalji --vrste sve)")
    u = sub.add_parser("uvezi", help="uvoz izabranih akata u propisi/podzakonski/")
    u.add_argument("--osnov", action="append", help="id zakona iz korpusa (može više puta)")
    u.add_argument("--samo", action="append", help="id podzakonskog akta (može više puta)")
    u.add_argument("--oblast", action="append", help="direktorijum oblasti, npr. pravosudje-kazneno-zakonodavstvo")
    u.add_argument("--novi", action="store_true", help="samo akti koji još nisu u registar/podzakonski-uvoz.json")
    u.add_argument("--vrste", type=lambda s: s.split(","), help="npr. uredba,pravilnik")
    u.add_argument("--kes", type=Path, default=uvoz_zakona.PODRAZUMEVANI_KES)
    s = sub.add_parser("osnovi", help="osnov donošenja iz uvoda svih akata u kešu → registar/podzakonski-osnov.json")
    s.add_argument("--kes", type=Path, default=uvoz_zakona.PODRAZUMEVANI_KES)
    sub.add_parser("dopuni", help="donosilac/položaj/osnov ponovo za uvezene akte (iz izvorni.txt, bez keša)")
    o = sub.add_parser("redosled", help="zakoni iz korpusa po broju podzakonskih akata")
    o.add_argument("--n", type=int, default=40)
    a = ap.parse_args(argv)

    if a.komanda == "registar":
        reg = napravi_registar(a.iz)
        REGISTAR.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in reg),
                            encoding="utf-8", newline="\n")
        print(f"{len(reg)} podzakonskih akata → {REGISTAR.relative_to(ROOT)}; "
              f"sa osnovom u PIS-u: {sum(bool(x['osnov_pis']) for x in reg)}")
        return 0
    if a.komanda == "uvezi":
        return uvezi(a)
    if a.komanda == "dopuni":
        print(", ".join(f"{k}: {v}" for k, v in sorted(dopuni_postojece().items())))
        return 0
    reg = [raspakuj(r) for r in ucitaj_jsonl(REGISTAR)]
    if a.komanda == "osnovi":
        if not (a.kes / "pis" / "tekstovi").is_dir():
            print(f"nema keša: {a.kes / 'pis' / 'tekstovi'}", file=sys.stderr)
            return 2
        izlaz = osnovi(reg, korpus(), a.kes)
        OSNOVI.write_text(json.dumps(izlaz, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
        print(", ".join(f"{k}: {v}" for k, v in izlaz["zbir"].items()) + f" → {OSNOVI.relative_to(ROOT)}")
        return 0
    for z, n, c in redosled(reg, korpus(), ucitaj_osnove())[:a.n]:
        print(f"{n:5}  {z}  ({', '.join(f'{v} {k}' for k, v in c.most_common())})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
