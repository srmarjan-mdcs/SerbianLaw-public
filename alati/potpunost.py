#!/usr/bin/env python3
"""Provera da je tekst svakog propisa u korpusu potpun, od PIS stranice do `clanovi.json`.

Provera numeracije (`kvalitet_korpusa.py`) vidi rupu usred akta, ali ne i kad nedostaje kraj ili prilog.
Zato se ovde poredi sam tekst, u dva koraka:

1. PIS stranica → `izvorni.txt`. Vidljivi tekst stranice čita se nezavisno od konvertora
   (`html.parser`, ne `pis_tekst.py`) i poredi sa `izvorni.txt` slovo po slovo. Sme da izostane samo
   poznata redakcijska napomena o izmeni. Za potpun akt u `registar/potpunost.json` ide otisak
   teksta stranice (SHA-256 slova i cifara) i broj znakova. HTML nije u repozitorijumu, pa CI poredi
   `izvorni.txt` sa tim otiskom: skraćen ili nepotpuno prenet tekst pada na proveri.
2. `izvorni.txt` → `clanovi.json`. Svaka reč izvornog teksta mora postojati u strukturisanom aktu.

    python3 alati/potpunost.py izmeri [--kes ../SerbianLaw-kes] [--samo <id>]   # korak 1, traži HTML
    python3 alati/potpunost.py popravi [--kes ../SerbianLaw-kes]                # ponovna konverzija iz keša
    python3 alati/potpunost.py proveri                                          # CI, bez HTML-a

`izmeri` upisuje samo potpune akte; za nepotpune ispisuje šta nedostaje i vraća grešku. Akti bez HTML-a
u kešu dobijaju `{"bez_izvora": razlog}`, tako da se vidi šta nije provereno.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from bisect import bisect_left
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTAR = ROOT / "registar" / "potpunost.json"
sys.path.insert(0, str(ROOT / "alati"))
from ingest import CLAN_RE, GLASNIK_RE, NEUNETE_OSTATAK_RE, NEUNETE_RE, SAMOSTALNI_RE, obradi, parse, popravi_zaglavlja, split_glasnik, u_latinicu  # noqa: E402

sys.path.insert(0, str(ROOT / "alati" / "izvori"))
import pis_tekst  # noqa: E402

NEZATVOREN_NAVODNIK_RE = re.compile(r'(<p\b(?:\s+[\w:-]+="[^"<>]*")*\s+style="[^"<>]*?)\s*>(?=[^"<>]*<)')
NEZATVOREN_PASUS_RE = re.compile(r'(<p\b(?:\s+[\w:-]+="[^"<>]*")*\s+[\w:-]+="[^"<>]*)(?=<)')  # <p class="a&nbsp;</p>
ZNAK_RE = re.compile(r"[^\W_]+")
STRANA_GLASNIKA_RE = re.compile(r"^(?:\s*[-–/]\s*\d+)+(?:,\s*\d+/\d{4}\s*[-–]\s*\d+)*\s*(?:\(ispravka\))?\s*$")  # „…, broj 47/2026-3“
NEVIDLJIVE = {"style", "script", "head", "title"}
BEZ_KRAJA = {"br", "hr", "img", "input", "meta", "link", "col", "wbr", "area", "base", "source"}
# redakcijski dodaci PIS-a koje konvertor namerno izostavlja (poredi se niz slova i cifara, bez razmaka)
DOZVOLJENO_RE = re.compile(
    r"(?:Реда\w{5,9}преч?ћ?ишћентекст|"  # i sa greškom u kucanju („Редакцисјки“, „прећишћен“)
    r"Служб\w{4,40}?\d{5,7}(?!\d)|"  # „*Службени гласник РС, бро 135/2004“
    r"(?:С?лужбени(?:гласник|лист)?(?:РС|СРС|СРЈ|СЦГ|СФРЈ|ФНРЈ)?|РС|види|Аутентичнотумачење|Међународниуговори|Просветнигласник|број|борј|бр|од|и|исправка|испр|др|закон|"
    r"УС|одлука|\d+)+)*", re.I)


def znaci(t: str) -> str:
    return "".join(ZNAK_RE.findall(t))


def otisak(z: str) -> str:
    return hashlib.sha256(z.encode()).hexdigest()[:20]


class _Vidljivo(HTMLParser):
    """Tekst stranice redom, uz oznaku da li je deo u `hide-change` (napomene o izmenama)."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stek: list[tuple[str, bool, int]] = []
        self.tekst: list[tuple[str, int]] = []  # (tekst, redni broj sakrivenog elementa ili 0)
        self.sakrivenih = 0

    def handle_starttag(self, tag, attrs):
        if tag in BEZ_KRAJA:
            return
        if tag == "body":  # <head> bez </head>: telo stranice ga zatvara, kao u pregledaču
            self.stek.clear()
        nev, sak = self.stek[-1][1:] if self.stek else (False, 0)
        klasa = dict(attrs).get("class") or ""
        if not sak and ("hide-change" in klasa or "redakcijskipreciscentekst" in klasa):
            self.sakrivenih += 1
            sak = self.sakrivenih
        self.stek.append((tag, nev or tag in NEVIDLJIVE, sak))

    def handle_endtag(self, tag):
        for i in range(len(self.stek) - 1, -1, -1):
            if self.stek[i][0] == tag:
                del self.stek[i:]
                return

    def handle_data(self, data):
        nev, sak = self.stek[-1][1:] if self.stek else (False, 0)
        if not nev:
            self.tekst.append((data, sak))


def uporedi(html: str, izvorni: str) -> list[str]:
    """Delovi vidljivog teksta stranice kojih nema u `izvorni.txt`, i redovi kojih nema na stranici."""
    p = _Vidljivo()
    html = pis_tekst.popravi_oznake(html)  # prvo: zatvara prekinut stil, da ga izrazi ispod ne zatvore na pogrešnom mestu
    # <p style="text-align: right; >У Београду</p>: navodnik koji nije zatvoren progutao bi tekst pasusa
    html = NEZATVOREN_NAVODNIK_RE.sub(r'\1">', html)
    html = NEZATVOREN_PASUS_RE.sub(r'\1">', html)
    p.feed(html)
    p.close()
    delovi = [(znaci(t), sak) for t, sak in p.tekst]
    izvor = "".join(z for z, _ in delovi)
    sakriven = bytearray().join(bytes([sak > 0]) * len(z) for z, sak in delovi)
    # isti niz bez sakrivenih delova: napomena ume da stoji usred reda („1.281,25<sup>1</sup> динара“)
    vidljivo = "".join(z for z, sak in delovi if not sak)
    mesto = [i for i, s in enumerate(sakriven) if not s] + [len(izvor)]  # vidljivi znak → mesto u celom nizu
    # važeća odredba koju je PIS greškom sakrio: mora biti u izvorni.txt kao i vidljiv tekst
    elementi: dict[int, list] = {}
    m = 0
    for (t, sak), (z_, _) in zip(p.tekst, delovi):
        if sak:
            el = elementi.setdefault(sak, ["", m, m])
            el[0] += t
            el[2] = m + len(z_)
        m += len(z_)
    odredbe = [(od, do) for t, od, do in elementi.values() if pis_tekst.je_sakrivena_odredba(re.sub(r"\s+", " ", t).strip())]
    nalazi, kraj = [], 0

    def manjak(od: int, do: int) -> None:
        deo = "".join(z for z, s in zip(izvor[od:do], sakriven[od:do]) if not s)
        nalazi.extend(f"sakrivena odredba, a ne napomena o izmeni: {izvor[a:b][:80]}…"
                      for a, b in odredbe if a >= od and b <= do)
        if deo and not DOZVOLJENO_RE.fullmatch(deo):
            nalazi.append(f"nedostaje {len(deo)} znakova: {deo[:80]}{'…' if len(deo) > 80 else ''}")

    for red in izvorni.splitlines():
        z = znaci(red)
        if not z:
            continue
        i = izvor.find(z, kraj)
        do = i + len(z)
        v = vidljivo.find(z, bisect_left(mesto, kraj))
        if v >= 0 and (i < 0 or mesto[v] < i):
            i, do = mesto[v], mesto[v + len(z) - 1] + 1
        if i < 0:
            nalazi.append(f"red kog nema na stranici (ili nije tim redom): {red[:80]}")
            continue
        manjak(kraj, i)
        kraj = do
    manjak(kraj, len(izvor))
    return nalazi


def _akti() -> list[tuple[str, str]]:
    return [(json.loads(m.read_text(encoding="utf-8"))["id"], str(m.parent))
            for m in sorted((ROOT / "propisi").glob("**/meta.json"))]


def _bez_izvora(d: str, razlog: str) -> dict:
    """`tekst` je otisak sadašnjeg teksta: raniji zapis istog teksta (poređen na drugoj mašini) i dalje važi."""
    return {"bez_izvora": razlog, "tekst": otisak(znaci((Path(d) / "izvorni.txt").read_text(encoding="utf-8")))}


def _glasnici(tekst: str) -> list[str]:
    """Brojevi glasnika iz zaglavlja teksta (verzija akta)."""
    redovi = u_latinicu("\n".join(tekst.splitlines()[:30])).splitlines()
    return next((split_glasnik(m.group(1)) for r in redovi if (m := GLASNIK_RE.search(r))), [])


def _izmeri(a: tuple[str, str, str]) -> tuple[str, dict, list[str]]:
    id_, d, kes = a
    meta = json.loads((Path(d) / "meta.json").read_text(encoding="utf-8"))
    guid = meta["izvor"].get("pis_guid")
    html = Path(kes) / "pis" / "tekstovi" / f"{guid}.html"
    if not guid or not html.exists():
        return id_, _bez_izvora(d, "PIS stranica nije u kešu"), []
    izvorni = (Path(d) / "izvorni.txt").read_text(encoding="utf-8")
    stranica = html.read_text(encoding="utf-8")
    nalazi = uporedi(stranica, izvorni)
    if nalazi and _glasnici(pis_tekst.html_u_tekst(stranica)) != _glasnici(izvorni):
        # akt je u međuvremenu osvežen (praćenje glasnika), a stranica u kešu je starija
        return id_, _bez_izvora(d, "stranica u kešu je druga verzija akta"), []
    z = znaci(izvorni)
    return id_, {"otisak": otisak(z), "znakova": len(z)}, nalazi


def izmeri(kes: Path, samo: set[str] | None = None) -> int:
    akti = [a for a in _akti() if not samo or a[0] in samo]
    stanje = json.loads(REGISTAR.read_text(encoding="utf-8")) if REGISTAR.exists() else {}
    if not samo:
        ids = {i for i, _ in akti}
        stanje = {i: v for i, v in stanje.items() if i in ids}
    nepotpuni = {}
    with ProcessPoolExecutor() as p:
        for id_, zapis, nalazi in p.map(_izmeri, [(i, d, str(kes)) for i, d in akti], chunksize=16):
            if nalazi:
                nepotpuni[id_] = nalazi
                stanje.pop(id_, None)
            elif "otisak" in zapis or stanje.get(id_, {}).get("otisak") != zapis.pop("tekst", None):
                stanje[id_] = zapis
    redovi = ",\n".join(f" {json.dumps(i, ensure_ascii=False)}: {json.dumps(stanje[i], ensure_ascii=False)}"
                        for i in sorted(stanje))
    REGISTAR.write_text("{\n" + redovi + "\n}\n", encoding="utf-8", newline="\n")
    for i, nalazi in nepotpuni.items():
        print(f"NEPOTPUN {i}")
        for n in nalazi[:5]:
            print(f"    {n}")
    bez = sum("bez_izvora" in v for v in stanje.values())
    print(f"poređeno sa PIS stranicom: {len(akti)}; nepotpunih: {len(nepotpuni)}; bez stranice u kešu (u registru): {bez}")
    return 1 if nepotpuni else 0


def _popravi(a: tuple[str, str, str]) -> tuple[str, str]:
    """Ponovna konverzija jednog akta iz sačuvane PIS stranice → (id, ishod)."""
    id_, d, kes = a
    dst = Path(d)
    meta = json.loads((dst / "meta.json").read_text(encoding="utf-8"))
    html = Path(kes) / "pis" / "tekstovi" / f"{meta['izvor'].get('pis_guid')}.html"
    if not html.exists():
        return id_, "nema stranice"
    stranica = html.read_text(encoding="utf-8")
    tekst = pis_tekst.html_u_tekst(stranica)
    izv = dst / "izvorni.txt"
    if tekst == izv.read_text(encoding="utf-8"):
        return id_, "isto"
    if uporedi(stranica, tekst):
        return id_, "preskočeno: konverzija nije potpuna"
    stari = json.loads((dst / "clanovi.json").read_text(encoding="utf-8"))
    podzakonski = meta["vrsta"] not in ("ustav", "ustavni_zakon", "zakon", "zakonik")
    try:
        novi = parse(tekst, podzakonski=podzakonski)
    except StopIteration:
        return id_, "preskočeno: akt nema članove"
    glasnici = [g["broj"] for g in meta["sluzbeni_glasnik"]]
    # akt sa istorijom verzija menja se samo ako je na stranici baš važeća verzija
    na_stranici = novi["sluzbeni_glasnik"] or []
    vazeca = na_stranici[-1:] == [meta["verzija"]["zakljucno_sa"]]
    if not (vazeca or not (dst / "istorija.json").exists() and novi["sluzbeni_glasnik"] == stari.get("sluzbeni_glasnik")):
        return id_, "preskočeno: stranica u kešu je druga verzija akta"
    osnovni = [c["broj"] for c in novi["clanovi"] if "samostalni_clan" not in c]
    if len(osnovni) != len(set(osnovni)) or len(novi["clanovi"]) < len(stari["clanovi"]):
        return id_, f"preskočeno: ponovljeni ili izgubljeni članovi ({len(stari['clanovi'])} → {len(novi['clanovi'])})"
    import uvoz_zakona  # uvoz_zakona uvozi ovaj modul
    izv.write_text(tekst, encoding="utf-8", newline="\n")
    meta["izvor"]["sha256_izvorni_txt"] = hashlib.sha256(izv.read_bytes()).hexdigest()
    # oznake problema se računaju ponovo: spojeni pasusi i rupe u numeraciji često nestanu
    ostali = [p for p in meta.get("problem", []) if p["kod"] in ("osnov_nepoznat", "polozaj_nepoznat")]
    meta.pop("problem", None)
    if problem := uvoz_zakona.problemi(novi, tekst, glasnici) + ostali:
        meta["problem"] = problem
    (dst / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    obradi(izv, dst)
    return id_, f"popravljeno: {len(stari['clanovi'])} → {len(novi['clanovi'])} članova"


def popravi(kes: Path) -> int:
    zbir = Counter()
    with ProcessPoolExecutor() as p:
        for id_, ishod in p.map(_popravi, [(i, d, str(kes)) for i, d in _akti()], chunksize=16):
            zbir[ishod.split(":")[0]] += 1
            if ishod not in ("isto", "nema stranice"):
                print(f"{id_}: {ishod}")
    print(", ".join(f"{k}: {v}" for k, v in sorted(zbir.items())))
    return 0


# --------------------------------------------------------------------------- izvorni.txt → clanovi.json

def _tekstovi(doc: dict):
    """Sav tekst strukturisanog akta; naslov dela koji važi za više članova broji se jednom."""
    yield from doc["uvod"]
    pre: dict[str, str | None] = {}
    for c in doc["clanovi"]:
        nov = False  # „Opšte odredbe“ u novoj glavi su nov naslov i kad glase isto
        for nivo in ("deo", "glava", "odeljak", "pododeljak"):
            nov = nov or c.get(nivo) != pre.get(nivo)
            if c.get(nivo) and nov:
                yield c[nivo]
            pre[nivo] = c.get(nivo)
        yield f"{c['broj']} {c.get('naslov') or ''}"
        for s in c["stavovi"]:
            yield s["tekst"]
            for t in s["tacke"]:
                yield t["tekst"]
                for pt in t.get("podtacke", []):
                    yield pt["tekst"]
            if s.get("nastavak"):
                yield s["nastavak"]
    for n in doc.get("napomene_redakcije", []):
        yield n["tekst"]
    for p in doc.get("prilozi", []):
        yield from p["tekst"]


def izgubljene_reci(izvorni: str, doc: dict) -> Counter:
    """Reči izvornog teksta kojih nema dovoljno puta u strukturisanom aktu."""
    def reci(t: str) -> Counter:
        return Counter(r.lower() for r in ZNAK_RE.findall(t))
    ima = Counter()
    for t in _tekstovi(doc):
        ima.update(reci(t))
    izvor = Counter()
    for red in popravi_zaglavlja([r.strip() for r in u_latinicu(izvorni).splitlines()]):
        # oznaka člana i naslovi dela sa samostalnim članovima: u strukturi su kao `broj` i `samostalni_clan`
        if m := NEUNETE_RE.match(red):
            red = NEUNETE_OSTATAK_RE.sub("", red[m.end():], count=1)
            red = re.sub(r"^\W*[A-ZČĆŠŽĐ]+\W*$", "", red)  # „… PREČIŠĆEN TEKST“ ZAKONA
        if m := SAMOSTALNI_RE.match(red):
            red = STRANA_GLASNIKA_RE.sub("", red[m.end():])
        izvor.update(reci("" if CLAN_RE.match(red) else red))
    return izvor - ima


# reči kojih opravdano ima manje nego u izvornom tekstu: {id akta: razlog}
IZUZECI = {
    "zakon-o-stanovanju": "PIS dvaput navodi isti samostalni član 15; ostaje jedan",
    "pravilnik-o-utvrdjivanju-mera-za-rano-otkrivanje-dijagnostiku-sprecavanje-sirenja-suzbijan-7-2010":
        "naslovi čl. 6. i 7. imaju isti prvi red („Mere na gazdinstvu …“); u strukturi je jednom, kao pododeljak",
    "izmene-i-dopune-tehnickih-propisa-koji-su-sastavni-deo-ustava-i-konvencije-medjunarodnog-s":
        "naslov „MOD“ iznad dva uzastopna člana je u strukturi jednom",
}
ZAVRSNA_RE = re.compile(r"stup\w* na snagu|primenj\w+|važi od|objav\w+|potpis\w+", re.I)


def _proveri(a: tuple[str, str]) -> tuple[str, str, int, dict, bool]:
    id_, d = a
    izvorni = (Path(d) / "izvorni.txt").read_text(encoding="utf-8")
    z = znaci(izvorni)
    doc = json.loads((Path(d) / "clanovi.json").read_text(encoding="utf-8"))
    kraj = " ".join(s["tekst"] for c in doc["clanovi"][-3:] for s in c["stavovi"])
    return id_, otisak(z), len(z), dict(izgubljene_reci(izvorni, doc)), bool(ZAVRSNA_RE.search(kraj))


def proveri() -> int:
    stanje = json.loads(REGISTAR.read_text(encoding="utf-8"))
    greske, bez_izvora, bez_kraja = [], [], []
    akti = _akti()
    with ProcessPoolExecutor() as p:
        for id_, o, n, izgubljeno, zavrsna in p.map(_proveri, akti, chunksize=16):
            zapis = stanje.get(id_)
            if zapis is None:
                greske.append(f"{id_}: nema ga u registar/potpunost.json (pokreni `potpunost.py izmeri`)")
            elif "bez_izvora" in zapis:
                bez_izvora.append(id_)
                if not zavrsna:
                    bez_kraja.append(id_)
            elif zapis["otisak"] != o:
                greske.append(f"{id_}: izvorni.txt nije isti kao PIS stranica ({n} znakova, na stranici {zapis['znakova']})")
            if izgubljeno and id_ not in IZUZECI:
                primer = ", ".join(list(izgubljeno)[:8])
                greske.append(f"{id_}: u clanovi.json nema {sum(izgubljeno.values())} reči iz izvorni.txt ({primer})")
    greske += [f"{i}: u registar/potpunost.json, a nema ga u korpusu" for i in sorted(set(stanje) - {i for i, _ in akti})]
    for g in greske:
        print("GREŠKA", g)
    for i in bez_kraja:
        print("UPOZORENJE", f"{i}: nije poređen sa PIS stranicom, a nema završne odredbe")
    print(f"Provereno akata: {len(akti)}, potpuno prema PIS stranici: {len(akti) - len(bez_izvora) - len(greske)}, "
          f"nije poređeno (nema stranice): {len(bez_izvora)}, grešaka: {len(greske)}")
    return 1 if greske else 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    pod = ap.add_subparsers(dest="komanda", required=True)
    m = pod.add_parser("izmeri", help="poredi korpus sa PIS stranicama iz keša i upisuje registar/potpunost.json")
    m.add_argument("--kes", type=Path, default=ROOT.parent / "SerbianLaw-kes")
    m.add_argument("--samo", action="append", help="id akta (može više puta)")
    n = pod.add_parser("popravi", help="ponovo pretvara sačuvane PIS stranice u izvorni.txt (posle izmene konvertora)")
    n.add_argument("--kes", type=Path, default=ROOT.parent / "SerbianLaw-kes")
    pod.add_parser("proveri", help="proverava korpus prema registru (CI, bez keša)")
    a = ap.parse_args(argv)
    if a.komanda == "izmeri":
        return izmeri(a.kes, set(a.samo or ()))
    return popravi(a.kes) if a.komanda == "popravi" else proveri()


if __name__ == "__main__":
    sys.exit(main())
