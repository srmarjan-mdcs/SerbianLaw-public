#!/usr/bin/env python3
"""Kapija kvaliteta: strukturne invarijante nad celim kanonskim korpusom (`propisi/`).

Za razliku od `proveri_korpus.py` (integritet fajlova: heševi, jedinstveni id-jevi),
ovde se traže greške uvoza i parsiranja koje prolaze tiho, a kvare pretragu,
čitanje odredbi i vezivanje Lean formalizacija:

  redosled_clanova          brojevi osnovnih članova ne rastu redom (npr. član ugovora upao među članove zakona)
  ponovljeni_brojevi        isti broj osnovnog člana dva puta (npr. ceo ugovor parsiran kao članovi)
  rupe_u_numeraciji         nedostaju brojevi članova (član nije prepoznat ili je izostavljen)
  broj_stava                odštampan broj „(2)“ nije broj stava u oznaci, stav je ostao među podtačkama ili je kazna zaseban stav
  naslov_clana_u_stavu      u tekstu stava stoji zaglavlje „Član N“ (propušten početak člana, ugovor u tekstu)
  uputi_na_nepostojeci      „članom N … ovog zakona“, a član N ne postoji u aktu
  napomena_u_stavu          redakcijska napomena PIS-a („Prestali su da važe (vidi …)“, „Čl. 153-177đ“) upisana kao stav
  prilog_u_tekstu           stav liči na prilog: ugovor, sporazum, tabela ili obrazac unet u član
  dugacak_stav              stav duži od DUGACAK znakova (tabela, prilog; skraćuje se za vektore)
  prazan_stav               stav bez teksta
  mesano_pismo              reč sa ćiriličnim i latiničnim slovima u izvornom tekstu (greška u izvoru ili kodiranju)
  los_znak                  znak zamene (U+FFFD) ili kontrolni znak u tekstu
  glasnik_format            broj glasnika nije oblika N/GGGG, godina van opsega ili ne odgovara datumu objave
  glasnik_redosled          glasnici nisu hronološki ili se ponavljaju
  verzija_glasnik           verzija.zakljucno_sa nije poslednji glasnik
  bez_clanova               akt nema nijedan član
  isti_tekst                dva akta imaju isti izvorni tekst (isti SHA-256)
  isti_naziv_i_glasnik      dva akta imaju isti naziv i osnovni glasnik
  glasnik_nije_u_zaglavlju  (iz meta.json) brojevi glasnika su iz registra, ne iz zaglavlja teksta
  glasnik_razlika           (iz meta.json) zaglavlje teksta i registar navode različite glasnike
  kratak_tekst              (iz meta.json) izvorni tekst je neobično kratak

Članovi za koje izvor kaže da su prestali da važe ili su brisani nisu rupa i nisu
nepostojeći cilj upućivanja.

Poznati nalazi se čuvaju u `registar/kvalitet-korpusa.json` (po aktu i vrsti), da ne
zavise od nečijeg pamćenja. `--proveri` vraća grešku samo za NOVE nalaze (kapija u CI-ju);
`--azuriraj` upisuje trenutno stanje kao poznato.

Upotreba:
    python alati/kvalitet_korpusa.py                 # izveštaj po vrstama
    python alati/kvalitet_korpusa.py --detalji KOD   # akti sa tom vrstom nalaza
    python alati/kvalitet_korpusa.py --proveri       # kapija: novi nalazi → izlaz 1
    python alati/kvalitet_korpusa.py --azuriraj      # zapiši trenutne nalaze kao poznate
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
from ingest import BROJ_STAVA_RE, KAZNA_RE, broj_stava  # noqa: E402

POZNATI = ROOT / "registar" / "kvalitet-korpusa.json"
DUGACAK = 8000
GODINE = (1900, 2100)

BROJ_RE = re.compile(r"^(\d+)")
# „Član N.“ sam u redu, ili na početku stava pa tekst člana (izvor spojio zaglavlje i prvi stav);
# „Član N. Zakona o …“ / „Član N. stav …“ na početku stava su upućivanja, ne zaglavlja
NASLOV_CLANA_RE = re.compile(
    r"(?:^|\n)\s*(?:Član|Члан)\s+\d+[a-zа-ш]?(?:\.?\s*(?:\n|$)|\.\s+(?!(?:Zakon|Ustav|Uredb|Pravilnik|Odluk|stav|tač|alinej|ovog|tog|ovoga|navedenog|Konvencij|Sporazum|Ugovor|Protokol|Statut)\w*)[A-ZČĆŽŠĐ])")
UPUT_RE = re.compile(
    r"\b(?:član|čl\.)\w*\s+(\d+)[a-z]?\.?(?:\s*(?:stav|st\.|tačk|tač\.|alinej)\w*\s*[\d)\.,\s]*(?:i\s*\d+\.?\s*)?)*\s*ovog\s+zakona",
    re.IGNORECASE)
PRILOG_RE = re.compile(
    r"^\s*(PRILOG|ANEKS|DODATAK|OBRAZAC|UGOVOR\s+O|SPORAZUM\s+(?:O|IZMEĐU)|KONVENCIJA|PROTOKOL|MEMORANDUM)\b")
CIR = "А-Яа-яЂЈЉЊЋЏђјљњћџ"
MESANO_RE = re.compile(rf"\b(?=\w*[{CIR}])(?=\w*[A-Za-zČĆŽŠĐčćžšđ])[\w{CIR}]+\b")
LOS_ZNAK_RE = re.compile("[�\x00-\x08\x0b\x0c\x0e-\x1f]")
# redakcijske napomene o članovima koji su prestali da važe ili su brisani (nisu rupa u parsiranju):
# „Чл. 28. и 29. / Престали су да важе“, „Чл. 1-65. / Престали…“, „Члан 12. / Брисан је…“
PRESTALI_RE = re.compile(
    r"(?:Чл\.|Члан|Čl\.|Član)\s+(\d+)[а-шa-zčćđšž]*\.?(?:\s*(?:и|i|-|–|до|do)\s*(\d+)[а-шa-zčćđšž]*\.?)?\s*(?:\([^)]*\))?\s*\n\s*"
    r"(?:Престал|Престао|Брисан|Prestal|Prestao|Brisan)")
GLASNIK_RE = re.compile(r"^(\d+)(?:-\d+)?/(\d{4})$")
# isto što alati/ingest.py izdvaja u napomene_redakcije; u stavu znači da ga ingest nije prepoznao
NAPOMENA_RE = re.compile(
    r"^(?:\d*\**\s*NAPOMENA IZDAVAČA\s*:|(?:Brisan[aoei]?|Presta(?:o|la|lo|li|le)) (?:je|su)\b.*\([Vv]idi"
    r"|(?:Čl\.|Član)\s+\d+[a-zčćđšž]*\.?\s*(?:-|–|i|do)\s*\d+[a-zčćđšž]*\.?$)")


def broj(b: str) -> int | None:
    m = BROJ_RE.match(b or "")
    return int(m.group(1)) if m else None


def stavovi(c: dict):
    for s in c.get("stavovi", []):
        yield s
        for t in s.get("tacke", []) or []:
            if isinstance(t, dict):
                yield t


def pogresni_brojevi_stavova(c: dict) -> list[str]:
    """Stavovi člana čiji se broj u oznaci ne slaže sa odštampanim."""
    st = c.get("stavovi") or []
    lose = [f"{b['id']}: kazna odvojena od stava" for a, b in zip(st, st[1:])
            if KAZNA_RE.match(b["tekst"]) and (a["tacke"] or a["tekst"].endswith(","))]
    if "jedinica" in c or not st or not BROJ_STAVA_RE.match(st[0]["tekst"]):
        return lose  # bez odštampanih brojeva; u aktu bez članova „(1)“ je podstav tačke
    for i, s in enumerate(st, 1):
        m = BROJ_STAVA_RE.match(s["tekst"])
        if m and m.group(1) + m.group(2) != broj_stava(s, i):
            lose.append(f"{s['id']}: odštampano ({m.group(1)}{m.group(2)})")
        for t in s["tacke"]:
            prva = next((n for p in t.get("podtacke", []) if (n := BROJ_STAVA_RE.match(p["tekst"]))), None)
            if prva and prva.group(1) != "1":
                lose.append(f"{t['id']}: podtačka ({prva.group(1)}) je možda stav")
    return lose


def proveri_akt(d: Path) -> tuple[dict, list[tuple[str, str]]]:
    """(meta, [(kod, opis)]) za jedan akt."""
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    nal: list[tuple[str, str]] = []
    cl_path = d / "clanovi.json"
    doc = json.loads(cl_path.read_text(encoding="utf-8")) if cl_path.exists() else {"clanovi": []}
    clanovi = doc.get("clanovi", [])
    osn = [c for c in clanovi if "samostalni_clan" not in c and "jedinica" not in c
           and "ponavljanje" not in c]  # tačke i odeljci nisu članovi; ponovljeni broj aneksa beleži uvoz

    if not clanovi:
        nal.append(("bez_clanova", "akt nema članova"))
    brojevi = [broj(c["broj"]) for c in osn]
    oznake = [c["broj"] for c in osn]
    if len(oznake) != len(set(oznake)):
        dup = [b for b, n in Counter(oznake).items() if n > 1]
        nal.append(("ponovljeni_brojevi", f"{len(dup)} ponovljenih: {', '.join(dup[:8])}"))
    pad = [(a, b) for a, b in zip(oznake, oznake[1:]) if (broj(b) or 0) < (broj(a) or 0)]
    if pad:
        nal.append(("redosled_clanova", "; ".join(f"{a} → {b}" for a, b in pad[:5])))
    bb = {b for b in brojevi if b is not None}
    izv_tekst = (d / "izvorni.txt").read_text(encoding="utf-8") if (d / "izvorni.txt").exists() else ""
    prestali: set[int] = set()
    for m in PRESTALI_RE.finditer(izv_tekst):
        od = int(m.group(1)); do = int(m.group(2)) if m.group(2) else od
        if 0 < do - od < 1000:
            prestali.update(range(od, do + 1))
        else:
            prestali.add(od)
    poznati = bb | prestali
    if bb:
        rupe = sorted(set(range(1, max(bb) + 1)) - poznati)
        if rupe:
            nal.append(("rupe_u_numeraciji", f"nedostaje {len(rupe)}: {', '.join(map(str, rupe[:10]))}"))

    for c in clanovi:
        samostalni = "samostalni_clan" in c
        nal += [("broj_stava", x) for x in pogresni_brojevi_stavova(c)]
        for s in stavovi(c):
            t = s.get("tekst") or ""
            sid = s.get("id", c.get("id", "?"))
            if not t.strip():
                nal.append(("prazan_stav", sid))
                continue
            if NAPOMENA_RE.match(t):
                nal.append(("napomena_u_stavu", f"{sid}: {t[:60]!r}"))
            if NASLOV_CLANA_RE.search(t):
                nal.append(("naslov_clana_u_stavu", sid))
            if PRILOG_RE.search(t):
                nal.append(("prilog_u_tekstu", f"{sid}: {t[:60]!r}"))
            if len(t) > DUGACAK:
                nal.append(("dugacak_stav", f"{sid}: {len(t)} znakova"))
            if LOS_ZNAK_RE.search(t):
                nal.append(("los_znak", sid))
            if not samostalni and bb:
                for m in UPUT_RE.finditer(t):
                    n = int(m.group(1))
                    if n not in poznati:
                        nal.append(("uputi_na_nepostojeci", f"{sid}: član {n}"))

    if izv_tekst:
        mes = sorted(set(MESANO_RE.findall(izv_tekst)))
        if mes:  # ingest ovo ispravlja pri prevodu u latinicu; ostaje samo u izvornom tekstu
            nal.append(("mesano_pismo", f"{len(mes)} reči: {', '.join(mes[:6])}"))
        if LOS_ZNAK_RE.search(izv_tekst):
            nal.append(("los_znak", "izvorni.txt"))

    # oznake koje je alat za uvoz već upisao u meta.json („problem“): ovde da bi sve bilo na jednom mestu
    for pr in meta.get("problem", []):
        if pr.get("kod") in ("glasnik_nije_u_zaglavlju", "glasnik_razlika", "kratak_tekst"):
            nal.append((pr["kod"], pr.get("opis", "")))
    gl = meta.get("sluzbeni_glasnik") or []
    for g in gl:
        b = (g.get("broj") or "").strip()
        m = GLASNIK_RE.match(b)
        if not m or not (GODINE[0] <= int(m.group(2)) <= GODINE[1]):
            nal.append(("glasnik_format", f"broj {b!r}"))
        elif g.get("datum_objave") and not g["datum_objave"].startswith(m.group(2)):
            nal.append(("glasnik_format", f"{b}: datum objave {g['datum_objave']}"))
    datumi = [g.get("datum_objave") for g in gl if g.get("datum_objave")]
    brg = [g.get("broj") for g in gl]
    if datumi != sorted(datumi) or len(brg) != len(set(brg)):
        nal.append(("glasnik_redosled", ", ".join(map(str, brg[:8]))))
    zs = (meta.get("verzija") or {}).get("zakljucno_sa")
    if gl and zs and zs != gl[-1].get("broj"):
        nal.append(("verzija_glasnik", f"zakljucno_sa {zs}, poslednji glasnik {gl[-1].get('broj')}"))
    return meta, nal


def skupi(koren: Path, alat: str | None = None) -> dict[str, list[tuple[str, str]]]:
    po_aktu: dict[str, list[tuple[str, str]]] = {}
    hes: dict[str, list[str]] = defaultdict(list)
    naziv_gl: dict[tuple, list[str]] = defaultdict(list)
    for mp in sorted(koren.glob("**/meta.json")):
        if alat and alat not in mp.read_text(encoding="utf-8"):
            continue
        meta, nal = proveri_akt(mp.parent)
        if alat and (meta.get("uvoz") or {}).get("alat") != alat:
            continue
        aid = meta.get("id") or mp.parent.name
        po_aktu[aid] = nal
        izv = mp.parent / "izvorni.txt"
        if izv.exists():
            hes[hashlib.sha256(izv.read_bytes()).hexdigest()].append(aid)
        gl = meta.get("sluzbeni_glasnik") or []
        naziv_gl[((meta.get("naziv") or "").casefold(), gl[0].get("broj") if gl else None)].append(aid)
    for grupa in hes.values():
        if len(grupa) > 1:
            for a in grupa:
                po_aktu[a].append(("isti_tekst", ", ".join(x for x in grupa if x != a)))
    for grupa in naziv_gl.values():
        if len(grupa) > 1:
            for a in grupa:
                po_aktu[a].append(("isti_naziv_i_glasnik", ", ".join(x for x in grupa if x != a)))
    return po_aktu


def kodovi_po_aktu(po_aktu: dict) -> dict[str, list[str]]:
    return {a: sorted({k for k, _ in n}) for a, n in sorted(po_aktu.items()) if n}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--koren", type=Path, default=ROOT / "propisi")
    ap.add_argument("--detalji", metavar="KOD")
    ap.add_argument("--alat", help="samo akti uvezeni ovim alatom (meta.json uvoz.alat), npr. alati/uvoz_zakona.py")
    ap.add_argument("--proveri", action="store_true", help="izlaz 1 ako ima nalaza koji nisu u registar/kvalitet-korpusa.json")
    ap.add_argument("--azuriraj", action="store_true", help="upiši trenutne nalaze kao poznate")
    ap.add_argument("--json", type=Path, help="pun izveštaj (svi nalazi sa opisom) u ovaj fajl")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    po_aktu = skupi(a.koren, a.alat)
    akata = len(po_aktu)
    po_kodu = Counter(k for n in kodovi_po_aktu(po_aktu).values() for k in n)
    nalaza = Counter(k for n in po_aktu.values() for k, _ in n)
    print(f"akata: {akata}, sa bar jednim nalazom: {sum(1 for n in po_aktu.values() if n)}")
    print(f"{'vrsta':<24}{'akata':>8}{'nalaza':>9}")
    for k, n in po_kodu.most_common():
        print(f"{k:<24}{n:>8}{nalaza[k]:>9}")

    if a.detalji:
        print()
        for aid, n in sorted(po_aktu.items()):
            for k, o in n:
                if k == a.detalji:
                    print(f"{aid}: {o}")
    if a.json:
        a.json.write_text(json.dumps({x: [{"kod": k, "opis": o} for k, o in n] for x, n in po_aktu.items() if n},
                                     ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    sada = kodovi_po_aktu(po_aktu)
    if a.azuriraj:
        POZNATI.write_text(json.dumps({"opis": "Poznati nalazi alati/kvalitet_korpusa.py po aktu; "
                                                "--proveri pada samo na nove.", "akti": sada},
                                      ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"\nupisano: {POZNATI.relative_to(ROOT).as_posix()} ({len(sada)} akata)")
    if a.proveri:
        poznato = json.loads(POZNATI.read_text(encoding="utf-8"))["akti"] if POZNATI.exists() else {}
        novo = {x: sorted(set(k) - set(poznato.get(x, []))) for x, k in sada.items()}
        novo = {x: k for x, k in novo.items() if k}
        reseno = sorted(x for x in poznato if x not in sada)
        if reseno:
            print(f"\nrešeno (može se skloniti sa --azuriraj): {len(reseno)} akata")
        if novo:
            print(f"\nNOVI NALAZI u {len(novo)} akata:")
            for x, k in list(novo.items())[:50]:
                print(f"  {x}: {', '.join(k)}")
            return 1
        print("\nnema novih nalaza")
    return 0


if __name__ == "__main__":
    sys.exit(main())
