#!/usr/bin/env python3
"""Uvoz svih zakona iz registra u korpus `propisi/` iz lokalnog PIS keša.

Za svaki zakon (vrste `ustavni_zakon`, `zakon` i `zakonik`) iz `registar/akti.jsonl` nalazi
keširani HTML (`<kes>/pis/tekstovi/<guid>.html`), pravi
`propisi/zakoni/<oblast>/<id>/` sa `izvorni.txt` (`pis_tekst.konvertuj`) i
`meta.json` (iz registra), pa pokreće `ingest.py` (`tekst.md`, `clanovi.json`).
Ne šalje nijedan mrežni zahtev. Ustav i pilot akti koji već postoje u
`propisi/` (prepoznaju se po PIS guid-u ili po imenu direktorijuma) se
preskaču i ne menjaju.

Upotreba:
    python alati/uvoz_zakona.py [--uzorak N] [--samo <id>] [--kes <dir>] [--izvestaj <json>]

`--uzorak N` uzima N akata raznovrsnih oblasti (deterministički: kružno po
oblastima, pa po id-ju). Ponovno pokretanje daje isti rezultat.

Akti koje `ingest.py` ne može čisto da razloži:
  * izostavljaju se (direktorijum se ne pravi, a ostatak ranijeg uvoza briše):
    nema keša, nema nijednog člana, ponovljeni brojevi članova (tipično zakoni
    o potvrđivanju međunarodnih ugovora: članovi ugovora unutar zakona) jer bi
    dali duplirane identifikatore odredbi;
  * uvoze se sa oznakom `"problem": [{"kod": ..., "opis": ...}]` u meta.json:
    rupe u numeraciji, poremećen redosled članova, glasnik koji nije u zaglavlju
    teksta ili se razlikuje od registra, kratak tekst.
Spisak po kategorijama ide u `--izvestaj` (JSON), a izostavljeni akti sa razlogom (pri
punom uvozu) u `registar/izostavljeni-akti.json`, koji koristi provera pokrivenosti u CI.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
sys.path.insert(0, str(ROOT / "alati" / "izvori"))
import bez_clanova  # noqa: E402
import ingest  # noqa: E402
import potpunost  # noqa: E402
from pis import latinica, slug  # noqa: E402
from pis_tekst import html_u_tekst  # noqa: E402

PODRAZUMEVANI_KES = ROOT.parent / "SerbianLaw-kes"
ZAKONI = ROOT / "propisi" / "zakoni"
VRSTE = ("ustavni_zakon", "zakon", "zakonik")
KRATAK_TEKST = 1000  # znakova izvornog teksta
MESECI = {m: i for i, m in enumerate(
    ("januara", "februara", "marta", "aprila", "maja", "juna", "jula", "avgusta",
     "septembra", "oktobra", "novembra", "decembra"), 1)}
# „14 od 7. februara 2022“ u zaglavlju prečišćenog teksta
DATUM_GLASNIKA_RE = re.compile(r"(\d+)\s+od\s+(\d{1,2})\.?\s*([a-zčćšžđ]+)\s+(\d{4})")
VEZNICI = {"i", "od", "sa", "u", "na", "za", "njihova"}
IZOSTAVLJA_SE = {"nepotpun_tekst", "nema_kesa", "nema_clanova", "ponovljeni_brojevi_clanova"}


def oblast_slug(r: dict) -> str:
    """Direktorijum oblasti: drugi nivo PIS klasifikacije bez rimskog broja (najviše 40 znakova).
    Međunarodni ugovori imaju poseban koren, pa dobijaju prefiks `mu-`."""
    put = r["oblast"]
    naziv = re.sub(r"^[IVXLC]+\s+", "", (put[1] if len(put) > 1 else put[0]).strip())
    s = slug(naziv, 40)
    if "-" in s and len(slug(naziv)) > 40:
        s = s.rsplit("-", 1)[0]  # ne seci reč
    while s.rsplit("-", 1)[-1] in VEZNICI and "-" in s:
        s = s.rsplit("-", 1)[0]  # ni završni veznik („…-zakonodavstvo-i“)
    return ("mu-" + s) if latinica(put[0]).startswith("MEĐUNARODNI") else s


def postojeci_akti() -> tuple[set[str], set[str]]:
    """(pis guid-ovi, imena direktorijuma) akata koji su u propisi/ a nisu nastali ovim uvozom."""
    guidi, imena = set(), set()
    for m in (ROOT / "propisi").glob("**/meta.json"):
        meta = json.loads(m.read_text(encoding="utf-8"))
        if "uvoz" in meta:
            continue
        guidi.add((meta.get("izvor") or {}).get("pis_guid"))
        imena.add(m.parent.name)
    return guidi, imena


def datumi_iz_zaglavlja(uvod: list[str]) -> dict[str, str]:
    """broj/godina → datum objave, iz zaglavlja izvornog teksta („br. 10 od 9. februara 2023, …“)."""
    datumi = {}
    for b in uvod:
        m = ingest.GLASNIK_RE.search(b)
        if not m:
            continue
        for broj, dan, mesec, god in DATUM_GLASNIKA_RE.findall(m.group(1)):
            if mesec in MESECI:
                try:
                    datumi.setdefault(f"{broj}/{god}", date(int(god), MESECI[mesec], int(dan)).isoformat())
                except ValueError:
                    pass
    return datumi


def broj_kljuc(b: str) -> tuple[int, str]:
    m = re.match(r"(\d+)(.*)", b)
    return int(m.group(1)), m.group(2)


def problem_ponavljanja(doc: dict) -> list[dict]:
    """Ponovljeni brojevi koje je `ingest.oznaci_ponavljanja` razdvojio posebnim id-em: beleži se, ne izostavlja."""
    pon = [c["broj"] for c in doc["clanovi"] if "ponavljanje" in c]
    if not pon:
        return []
    return [{"kod": "ponovljena_numeracija",
             "opis": f"isti broj više puta u tekstu (aneks, dodatak ili greška u aktu), {len(pon)} odredaba: "
                     f"{', '.join(pon[:10])}{' …' if len(pon) > 10 else ''}"}]


def problemi_jedinica(doc: dict) -> list[dict]:
    """Numeracija akta bez članova (tačke ili odeljci, vidi `alati/bez_clanova.py`)."""
    out = []
    out += problem_ponavljanja(doc)
    brojevi = [c["broj"] for c in doc["clanovi"] if c["jedinica"] != "tekst" and "ponavljanje" not in c]
    if len(brojevi) != len(set(brojevi)):
        dup = sorted({b for b in brojevi if brojevi.count(b) > 1})
        out.append({"kod": "ponovljeni_brojevi_clanova",
                    "opis": f"ponovljeni brojevi tačaka: {', '.join(dup[:10])}{' …' if len(dup) > 10 else ''}"})
    nedostaju, nizovi = [], defaultdict(list)
    for c in doc["clanovi"]:
        if c["jedinica"] != "tekst":
            odeljak, _, broj = c["broj"].rpartition("-")
            nizovi[odeljak].append(bez_clanova.rimski(broj) if c["jedinica"] == "odeljak" else broj_kljuc(broj)[0])
    for odeljak, niz in nizovi.items():
        nedostaju += [f"{odeljak}-{n}" if odeljak else str(n) for n in sorted(set(range(1, max(niz) + 1)) - set(niz))]
    if nedostaju:
        out.append({"kod": "rupe_u_numeraciji",
                    "opis": f"nedostaje {len(nedostaju)} brojeva tačaka: {', '.join(nedostaju[:10])}"
                            f"{' …' if len(nedostaju) > 10 else ''}"})
    if doc.get("nejasna_numeracija"):
        out.append({"kod": "nejasna_numeracija",
                    "opis": f"na {doc['nejasna_numeracija']} mesta broj može pripadati i unutrašnjem spisku i tačkama akta"})
    akata = sum(b.startswith("Na osnovu ") for p in doc.get("prilozi", []) for b in p["tekst"])
    if akata:
        out.append({"kod": "vise_akata_u_tekstu",
                    "opis": f"iza potpisa ima još akata ({akata}); njihov tekst je u prilogu, bez podele na odredbe"})
    return out


def problemi(doc: dict, tekst: str, reg_gl: list[str]) -> list[dict]:
    if any("jedinica" in c for c in doc["clanovi"]):
        return problemi_jedinica(doc) + problemi_glasnika(doc, tekst, reg_gl)
    out = problem_ponavljanja(doc)
    osn = [c["broj"] for c in doc["clanovi"] if "samostalni_clan" not in c and "ponavljanje" not in c]
    brojevi = [broj_kljuc(b)[0] for b in osn]
    if len(osn) != len(set(osn)):
        dup = sorted({b for b in osn if osn.count(b) > 1}, key=broj_kljuc)
        out.append({"kod": "ponovljeni_brojevi_clanova",
                    "opis": f"ponovljeni brojevi članova: {', '.join(dup[:10])}{' …' if len(dup) > 10 else ''}"})
    elif len(sam := [(c["samostalni_clan"]["sluzbeni_glasnik"][0], c["broj"]) for c in doc["clanovi"]
                     if "samostalni_clan" in c and "ponavljanje" not in c]) != len(set(sam)):
        dup = sorted({f"{b} ({g})" for g, b in sam if sam.count((g, b)) > 1})
        out.append({"kod": "ponovljeni_brojevi_clanova",
                    "opis": f"ponovljeni samostalni članovi iz istog glasnika: {', '.join(dup[:10])}"})
    else:
        if any(b < a for a, b in zip(brojevi, brojevi[1:])):
            out.append({"kod": "redosled_clanova", "opis": "brojevi članova ne rastu redom"})
        nedostaju = sorted(set(range(1, max(brojevi) + 1)) - set(brojevi)) if brojevi else []
        if nedostaju:
            prikaz = ", ".join(map(str, nedostaju[:10])) + (" …" if len(nedostaju) > 10 else "")
            out.append({"kod": "rupe_u_numeraciji",
                        "opis": f"nedostaje {len(nedostaju)} brojeva članova: {prikaz}"})
    return out + problemi_glasnika(doc, tekst, reg_gl)


def problemi_glasnika(doc: dict, tekst: str, reg_gl: list[str]) -> list[dict]:
    out = []
    if doc["sluzbeni_glasnik"] is None:
        out.append({"kod": "glasnik_nije_u_zaglavlju",
                    "opis": "zaglavlje teksta nema brojeve glasnika; sluzbeni_glasnik je iz registra"})
    elif doc["sluzbeni_glasnik"] != reg_gl:
        out.append({"kod": "glasnik_razlika",
                    "opis": f"zaglavlje teksta: {', '.join(doc['sluzbeni_glasnik'])}; registar: {', '.join(reg_gl)}"})
    if len(tekst) < KRATAK_TEKST:
        out.append({"kod": "kratak_tekst", "opis": f"izvorni tekst ima {len(tekst)} znakova"})
    return out


def napravi_meta(r: dict, html: Path, izv: Path, uvod: list[str], probl: list[dict]) -> dict:
    pis = r["izvori"]["pis"]
    datumi = datumi_iz_zaglavlja(uvod)
    gl = [{"broj": g["broj"], "opis": "osnovni tekst" if g["uloga"] == "osnovni" else None,
           "uloga": g["uloga"], "datum_objave": datumi.get(g["broj"])} for g in r["glasnik"]]
    nedostaje = ["donosilac"] + [f"sluzbeni_glasnik[{g['broj']}].datum_objave" for g in gl if not g["datum_objave"]]
    meta = {
        "id": r["id"],
        "naziv": r["naziv_lat"],
        "vrsta": r["vrsta"],
        "donosilac": None,
        "oblast": [re.sub(r"\s+", " ", latinica(x)).strip() for x in r["oblast"]],
        "status": r["status"],
        "sluzbeni_glasnik": gl,
        "verzija": {"zakljucno_sa": gl[-1]["broj"],
                    "vrsta_teksta": "redakcijski prečišćen tekst (PIS, nezvanični)"},
        "izvor": {
            "naziv": "Pravno-informacioni sistem Republike Srbije (PIS)",
            "url": pis["url"],
            "url_teksta": pis["tekst"],
            "pis_guid": pis["guid"],
            "pis_id": pis["id"],
            "verzija_guid": pis.get("verzija_guid"),
            "eli": r.get("eli"),
            "glasnici_u_pis": [g["broj"] for g in gl],
            # registar nema datum preuzimanja: datum izmene keširanog HTML-a
            "preuzeto": date.fromtimestamp(html.stat().st_mtime).isoformat(),
            "pismo_izvornog": "ćirilica (latinica u tekst.md i clanovi.json je transliteracija)",
            "sha256_izvorni_txt": hashlib.sha256(izv.read_bytes()).hexdigest(),
            "napomena": ("Redakcijski prečišćen tekst iz PIS-a. Merodavan je tekst objavljen "
                         "u Službenom glasniku RS."),
        },
        "uvoz": {
            "alat": "alati/uvoz_zakona.py",
            "izvor_metapodataka": "registar/akti.jsonl",
            "datum_objave_iz": "zaglavlje izvornog teksta (PIS), kad se broj poklapa sa registrom",
            "nedostaje": nedostaje,
        },
    }
    if probl:
        meta["problem"] = probl
    return meta


# „… текст. Члан 3. Надлежни орган …“ i „… Чл. 1. до 80. Престали су …“ usred reda
_SLOVO = "[а-шђјљњћџ]"  # slovna oznaka člana („Члан 12ђ.“)
SPOJENI_CLAN_RE = re.compile(rf"(?<=\S)[ \t]+((?:Члан \d+{_SLOVO}?\.|Чл\. \d+{_SLOVO}?\.? (?:до|и|-|–) \d+{_SLOVO}?\.?)\**)[ \t]+")


_GLASNIK_POCETAK = r"[„\"“]Службени (?:гласник|лист)"


def razdvoji_zaglavlje(zaglavlje: str) -> str:
    """Zaglavlje bez pasusa („Редакцијски пречишћен текст ЗАКОН о водама „Службени гласник РС“,
    бр. … 2010. Уводна одредба“): naziv, glasnik i naslov ispred prvog člana u posebne redove."""
    z = re.sub(r"(?<=\S)[ \t]+((?:УСТАВНИ )?ЗАКОН(?:ИК)?\b)", r"\n\1", zaglavlje)
    z = re.sub(rf"^((?:УСТАВНИ )?ЗАКОН(?:ИК)?\b[^\n„\"“]*?)[ \t]+(?={_GLASNIK_POCETAK})", r"\1\n", z, flags=re.M)
    # naslov odmah posle glasnika: „… 30 од 7. маја 2010. Уводна одредба“
    return re.sub(rf"^({_GLASNIK_POCETAK}[^\n]*\d{{4}}\.)[ \t]+([А-ШЂЈЉЊЋЏ][^\n\d]*)$", r"\1\n\2", z, flags=re.M)


def razdvoji_spojene_clanove(tekst: str) -> str:
    tekst = SPOJENI_CLAN_RE.sub(r"\n\1\n", tekst)
    m = re.search(r"^Чл(?:ан|\.) \d", tekst, flags=re.M)
    kraj = m.start() if m else len(tekst)
    return razdvoji_zaglavlje(tekst[:kraj]) + tekst[kraj:]


def spojeni_clanovi(tekst: str) -> str | None:
    """Tekst sa izdvojenim zaglavljima članova, ako akt ima članove u istim redovima sa tekstom (PIS HTML bez
    pasusa); None kad ih nema. Upućivanja („… Član 5. Zakona“) ne prolaze: članovi moraju ići redom od 1."""
    razdvojen = razdvoji_spojene_clanove(tekst)
    doc = ingest.parse(razdvojen, podzakonski=True)
    brojevi = [c["broj"] for c in doc["clanovi"] if "jedinica" not in c]
    return razdvojen if len(brojevi) > 1 and brojevi == [str(n) for n in range(1, len(brojevi) + 1)] else None


def uzorak(redovi: list[dict], n: int) -> list[dict]:
    po_oblasti: dict[str, list[dict]] = defaultdict(list)
    for r in sorted(redovi, key=lambda r: r["id"]):
        po_oblasti[oblast_slug(r)].append(r)
    izabrani, k = [], 0
    while len(izabrani) < n and any(len(v) > k for v in po_oblasti.values()):
        for o in sorted(po_oblasti):
            if k < len(po_oblasti[o]) and len(izabrani) < n:
                izabrani.append(po_oblasti[o][k])
        k += 1
    return izabrani


def uvezi(r: dict, kes: Path, koren: Path = ZAKONI, dopuna=None) -> tuple[str, list[dict], Path]:
    """Vraća (ishod, problemi, direktorijum); ishod je 'cist', 'problem' ili 'izostavljen'.
    `koren`: `propisi/zakoni` ili `propisi/podzakonski`; `dopuna(meta, r, doc)` dopunjuje meta.json
    (podzakonski akti: donosilac, položaj u hijerarhiji, osnov donošenja)."""
    dst = koren / oblast_slug(r) / r["id"]
    html = kes / "pis" / "tekstovi" / f"{r['izvori']['pis']['guid']}.html"
    if not html.exists():
        return izostavi(dst, [{"kod": "nema_kesa", "opis": f"nema {html.name} u kešu"}])
    tekst = html_u_tekst(html.read_text(encoding="utf-8"))
    spojeni = []
    try:
        doc = ingest.parse(tekst, podzakonski=koren != ZAKONI)
        if "jedinica" in doc["clanovi"][0] and spojeni_clanovi(tekst):
            raise StopIteration
    except StopIteration:
        # HTML bez pasusa: više članova u jednom redu. Zaglavlja članova se izdvajaju u
        # sopstvene redove, a akt ide uz oznaku problema (naslovi mogu ostati spojeni).
        razdvojen = razdvoji_spojene_clanove(tekst)
        try:
            doc = ingest.parse(razdvojen, podzakonski=koren != ZAKONI)
        except StopIteration:
            return izostavi(dst, [{"kod": "nema_clanova",
                                   "opis": f"ingest ne nalazi nijedan član ({len(tekst)} znakova)"}])
        tekst = razdvojen
        spojeni = [{"kod": "spojeni_pasusi",
                    "opis": "PIS HTML nema podelu na pasuse; zaglavlja članova izdvojena automatski"}]
    reg_gl = [g["broj"] for g in r["glasnik"]]
    if not reg_gl:
        return izostavi(dst, [{"kod": "nema_glasnika", "opis": "registar nema broj glasila, pa verzija nije poznata"}])
    probl = spojeni + problemi(doc, tekst, reg_gl)
    if manjak := potpunost.uporedi(html.read_text(encoding="utf-8"), tekst):
        return izostavi(dst, [{"kod": "nepotpun_tekst", "opis": "; ".join(manjak[:3])}])
    if any(p["kod"] in IZOSTAVLJA_SE for p in probl):
        return izostavi(dst, probl)
    dst.mkdir(parents=True, exist_ok=True)
    stara = json.loads((dst / "meta.json").read_text(encoding="utf-8")) if (dst / "meta.json").exists() else {}
    izv = dst / "izvorni.txt"
    izv.write_text(tekst, encoding="utf-8", newline="\n")  # isto što i pis_tekst.konvertuj
    meta = napravi_meta(r, html, izv, doc["uvod"], probl)
    if dopuna:
        meta = dopuna(meta, r, doc)
    if (stara.get("izvor") or {}).get("sha256_izvorni_txt") == meta["izvor"]["sha256_izvorni_txt"]:
        # isti tekst: datum preuzimanja ostaje (keš se osvežava, a tekst nije novi)
        meta["izvor"]["preuzeto"] = stara["izvor"].get("preuzeto", meta["izvor"]["preuzeto"])
    (dst / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8", newline="\n")
    ingest.obradi(izv, dst)
    return ("problem" if probl else "cist"), probl, dst


def izostavi(dst: Path, probl: list[dict]) -> tuple[str, list[dict], Path]:
    # ostatak ranijeg uvoza istog akta (samo direktorijum koji je napravio ovaj alat)
    meta = dst / "meta.json"
    if meta.exists() and "uvoz" in json.loads(meta.read_text(encoding="utf-8")):
        shutil.rmtree(dst)
    return "izostavljen", probl, dst


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--uzorak", type=int, help="uvezi N akata raznovrsnih oblasti")
    ap.add_argument("--samo", action="append", help="uvezi samo akt sa ovim id-jem (može više puta)")
    ap.add_argument("--kes", type=Path, default=PODRAZUMEVANI_KES)
    ap.add_argument("--izvestaj", type=Path, help="JSON sa ishodom po aktu i kategorijama problema")
    a = ap.parse_args(argv)

    redovi = [json.loads(x) for x in (ROOT / "registar" / "akti.jsonl").read_text(encoding="utf-8").splitlines()
              if x.strip()]
    guidi, imena = postojeci_akti()
    preskoceni = [r["id"] for r in redovi if r["vrsta"] in VRSTE
                  and (r["izvori"]["pis"]["guid"] in guidi or r["id"] in imena)]
    redovi = [r for r in redovi if r["vrsta"] in VRSTE and r["id"] not in preskoceni]
    if a.samo:
        redovi = [r for r in redovi if r["id"] in a.samo]
        if not redovi:
            print(f"nema akta {a.samo} (ili je pilot akt koji se ne menja)", file=sys.stderr)
            return 2
    elif a.uzorak:
        redovi = uzorak(redovi, a.uzorak)

    ishodi: dict[str, dict] = {}
    kategorije: dict[str, list[str]] = defaultdict(list)
    for n, r in enumerate(sorted(redovi, key=lambda r: r["id"]), 1):
        ishod, probl, dst = uvezi(r, a.kes)
        ishodi[r["id"]] = {"ishod": ishod, "direktorijum": dst.relative_to(ROOT).as_posix(),
                           "medjunarodni_ugovor": r["oblast"][0].startswith("МЕЂУНАРОДНИ"), "problem": probl}
        for p in probl:
            kategorije[p["kod"]].append(r["id"])
        if n % 100 == 0:
            print(f"{n}/{len(redovi)}", flush=True)

    zbir = defaultdict(int)
    for v in ishodi.values():
        zbir[v["ishod"]] += 1
    print(f"uvezeno čisto: {zbir['cist']}, sa problemom: {zbir['problem']}, izostavljeno: {zbir['izostavljen']}"
          f"; preskočeno (pilot): {len(preskoceni)}")
    for k, v in sorted(kategorije.items()):
        print(f"  {k}: {len(v)}")
    if not (a.samo or a.uzorak):
        # spisak izostavljenih sa razlogom; CI (proveri_korpus.py) traži da svaki zakon sa
        # tekstom bude ili u propisi/ ili ovde
        izost = {i: {"kod": v["problem"][0]["kod"], "opis": v["problem"][0]["opis"],
                     "medjunarodni_ugovor": v["medjunarodni_ugovor"]}
                 for i, v in sorted(ishodi.items()) if v["ishod"] == "izostavljen"}
        (ROOT / "registar" / "izostavljeni-akti.json").write_text(
            json.dumps(izost, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    if a.izvestaj:
        a.izvestaj.parent.mkdir(parents=True, exist_ok=True)
        a.izvestaj.write_text(json.dumps({"zbir": zbir, "preskoceno": preskoceni, "kategorije": kategorije,
                                          "akti": ishodi}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
