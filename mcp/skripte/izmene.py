#!/usr/bin/env python3
"""Objava samo izmenjenih akata u D1, umesto brisanja i ponovnog upisa cele baze.

D1 naplaćuje upisane redove (i redove indeksa) preko 50 M mesečno, a pun upis celog korpusa je
više miliona redova po objavi. Zato svako izdanje nosi i otiske akata:

  * `otisci_akata` (pravi izgradi_indeks.py) i `otisci_vektora` (vektori_lokalno.py): po aktu jedan red
    sa otiskom njegovih redova u svakoj tabeli, i `baza`, početak opsega rednih brojeva akta;
  * `otisak_seme` u `meta` i `vektori_meta`: promena šeme traži pun upis.

Pred objavu se otisci pročitaju iz produkcijske D1 (čitanje je praktično besplatno), uporede sa novom
izgradnjom, i napiše se `build/<deo>-izmene.sql`: DELETE i INSERT samo za akte i tabele koji se
razlikuju. Baza sama nosi svoje stanje, pa ne zavisi od fajlova prethodne objave na laptopu, a posle
Time Travel povratka otisci opet odgovaraju podacima.

Redni brojevi (`odredbe.rb`, `vektori.ord`) zavise samo od id-ja akta i mesta u aktu, pa nov akt ne
pomera redove ostalih akata.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import sys
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

BUILD = Path(__file__).resolve().parent.parent / "build"

OPSEG = 1 << 17         # najviše redova (član, stav, tačka) po aktu
_HES_BITOVA = 36        # 36 + 17 = 53 bita: najveći ceo broj koji JavaScript tačno čuva
MAX_NAREDBE = 90_000    # bajtova; D1 limit je 100 KB po SQL naredbi
DEO_TEKSTA = 20_000     # znakova; i sa ćirilicom i udvojenim navodnicima ispod MAX_NAREDBE
STRANA = 2_000          # otisaka po upitu


# --------------------------------------------------------------------------- redni brojevi

def baze_akata(akti: Iterable[str]) -> dict[str, int]:
    """Početak opsega rednih brojeva po aktu, iz heša id-ja (ne zavisi od ostalih akata). U slučaju
    sudara kasniji id dobija sledeći slobodan opseg; ako se to kasnije promeni, akt se samo ponovo upiše."""
    zauzeto: set[int] = set()
    out = {}
    for a in sorted(akti):
        h = int.from_bytes(hashlib.sha256(a.encode()).digest()[:8], "big") >> (64 - _HES_BITOVA)
        while h in zauzeto:
            h = (h + 1) % (1 << _HES_BITOVA)
        zauzeto.add(h)
        out[a] = h * OPSEG
    return out


# --------------------------------------------------------------------------- SQL

def sql_lit(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (bytes, bytearray, memoryview)):
        return "X'" + bytes(v).hex() + "'"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def naredbe_ins(tabela: str, kolone: list[str], redovi: Iterable[tuple], po: int = 50) -> Iterator[str]:
    """INSERT naredbe od najviše `po` redova i MAX_NAREDBE bajtova."""
    glava = f"INSERT INTO {tabela} ({','.join(kolone)}) VALUES\n"
    deo: list[str] = []
    vel = 0
    for r in redovi:
        t = "(" + ",".join(map(sql_lit, r)) + ")"
        n = len(t.encode("utf-8")) + 2
        if n > MAX_NAREDBE and any(isinstance(x, str) and len(x) > DEO_TEKSTA for x in r):
            # red duži od jedne naredbe (npr. član sa celim ugovorom kao prilogom): najduža tekstualna
            # kolona se upisuje u delovima, INSERT sa prvim delom pa UPDATE … || za ostale
            k = max((i for i, x in enumerate(r) if isinstance(x, str)), key=lambda i: len(r[i]))
            delovi = [r[k][i:i + DEO_TEKSTA] for i in range(0, len(r[k]), DEO_TEKSTA)]
            yield glava + "(" + ",".join(sql_lit(delovi[0] if i == k else x) for i, x in enumerate(r)) + ");"
            if tabela == "odredbe_fts":
                # FTS bez sadržaja (content='') ne prima UPDATE: indeksira se samo početak takvog stava
                continue
            for d in delovi[1:]:
                yield (f"UPDATE {tabela} SET {kolone[k]} = {kolone[k]} || {sql_lit(d)} "
                       f"WHERE {kolone[0]} = {sql_lit(r[0])};")
            continue
        if deo and (len(deo) >= po or vel + n > MAX_NAREDBE):
            yield glava + ",\n".join(deo) + ";"
            deo, vel = [], 0
        deo.append(t)
        vel += n
    if deo:
        yield glava + ",\n".join(deo) + ";"


# --------------------------------------------------------------------------- otisci

def otisak_seme(sema: str) -> str:
    return hashlib.sha256(sema.encode()).hexdigest()[:16]


class Otisci:
    """Otisak redova po aktu i tabeli, redom kojim se upisuju."""

    def __init__(self) -> None:
        self._h: dict[str, dict[str, "hashlib._Hash"]] = defaultdict(dict)

    def dodaj(self, akt: str, tabela: str, red: Iterable) -> None:
        h = self._h[akt].setdefault(tabela, hashlib.sha256())
        h.update(json.dumps(list(red), ensure_ascii=False).encode("utf-8") + b"\n")

    def redovi(self, baze: dict[str, int]) -> list[tuple[str, int, str]]:
        return [(a, baze[a], json.dumps({t: h.hexdigest()[:16] for t, h in sorted(self._h[a].items())}))
                for a in sorted(baze)]


# --------------------------------------------------------------------------- opis delova baze

def _po_aktu(kolona: str) -> Callable[[str, int], str]:
    return lambda akt, baza: f"{kolona} = {sql_lit(akt)}"


def _po_prefiksu(kolona: str) -> Callable[[str, int], str]:
    # id odredbe je `akt/…`; opseg umesto LIKE koristi indeks ('0' je prvi znak posle '/')
    return lambda akt, baza: f"{kolona} >= {sql_lit(akt + '/')} AND {kolona} < {sql_lit(akt + '0')}"


def _po_opsegu(kolona: str) -> Callable[[str, int], str]:
    return lambda akt, baza: f"{kolona} >= {baza} AND {kolona} < {baza + OPSEG}"


@dataclass(frozen=True)
class Deo:
    ime: str                                          # fajlovi build/<ime>.sql i build/<ime>.sqlite
    meta: str
    otisci: str
    po_aktu: dict[str, Callable[[str, int], str]]     # tabela → uslov za redove jednog akta
    cele: tuple[str, ...]                             # male tabele koje se uvek upisuju cele
    po: int = 50                                      # redova po INSERT naredbi


KORPUS = Deo("korpus", "meta", "otisci_akata", {
    "akti": _po_aktu("id"),
    "glasnici": _po_aktu("akt_id"),
    "odredbe": _po_opsegu("rb"),       # uz njih i odredbe_fts
    "verzije": _po_prefiksu("odredba_id"),
    "upucivanja": _po_prefiksu("izvor_id"),
    "pojmovi": _po_prefiksu("odredba_id"),
    "lean_reference": _po_prefiksu("odredba_id"),
    "osnov_donosenja": _po_aktu("akt_id"),
}, ("nalazi", "nalazi_odredbe", "meta"))

VEKTORI = Deo("vektori", "vektori_meta", "otisci_vektora", {
    "vektori": _po_opsegu("ord"),
}, ("vektori_projekcija", "vektori_blokovi", "vektori_meta"), po=20)


def fts_red(rb: int, tekst: str, naslov: str | None, samostalni_glasnik: str | None) -> tuple[int, str, str]:
    """Red indeksa odredbe_fts za jedan stav."""
    from normalizacija import normalizuj
    n = f"{naslov or ''} samostalni clan {samostalni_glasnik}" if samostalni_glasnik else (naslov or "")
    return rb, normalizuj(tekst), normalizuj(n)


# --------------------------------------------------------------------------- razlika

def _kolone(con: sqlite3.Connection, tabela: str) -> list[str]:
    return [r[1] for r in con.execute(f"PRAGMA table_info({tabela})")]


def _upisa_po_redu(con: sqlite3.Connection, tabela: str) -> int:
    """Koliko upisanih redova D1 računa po redu tabele: sam red i po jedan za svaki indeks."""
    indeksa = con.execute("SELECT count(*) FROM sqlite_master WHERE type = 'index' AND tbl_name = ?", (tabela,)).fetchone()[0]
    bez_rowid = "WITHOUT ROWID" in con.execute("SELECT sql FROM sqlite_master WHERE name = ?", (tabela,)).fetchone()[0]
    return indeksa if bez_rowid and indeksa else 1 + indeksa


def napisi_izmene(con: sqlite3.Connection, deo: Deo, stari: dict[str, tuple[int, dict]], izlaz: Path) -> dict:
    """Piše SQL koji bazu sa otiscima `stari` dovodi na stanje lokalne baze `con`. Vraća broj akata i
    donju procenu upisanih redova: bez brisanja i bez unutrašnjih tabela FTS indeksa, koje D1 takođe broji."""
    novi = {a: (b, json.loads(o)) for a, b, o in con.execute(f"SELECT akt_id, baza, otisci FROM {deo.otisci}")}
    promenjeni = sorted(a for a in stari.keys() | novi.keys() if stari.get(a) != novi.get(a))
    upisa = 0

    def ins(f, tabela: str, uslov: str = "1") -> None:
        nonlocal upisa
        kolone = _kolone(con, tabela)
        redovi = con.execute(f"SELECT {','.join(kolone)} FROM {tabela} WHERE {uslov}").fetchall()
        upisa += len(redovi) * _upisa_po_redu(con, tabela)
        for n in naredbe_ins(tabela, kolone, redovi, deo.po):
            f.write(n + "\n")
        if tabela == "odredbe":
            fts = [fts_red(*r) for r in con.execute(
                f"SELECT rb, tekst, naslov, samostalni_glasnik FROM odredbe WHERE nivo = 'stav' AND {uslov} ORDER BY rb")]
            upisa += len(fts)
            for n in naredbe_ins("odredbe_fts", ["rowid", "tekst", "naslov"], fts, deo.po):
                f.write(n + "\n")

    with izlaz.open("w", encoding="utf-8", newline="\n") as f:
        # prvo sva brisanja: opseg ili id koji je akt napustio sme odmah da preuzme drugi akt
        za_upis = []
        for a in promenjeni:
            sb, so = stari.get(a, (None, {}))
            nb, no = novi.get(a, (None, {}))
            for t, uslov in deo.po_aktu.items():
                if sb == nb and so.get(t) == no.get(t):
                    continue
                if t in so:
                    if t == "odredbe":
                        f.write(f"DELETE FROM odredbe_fts WHERE {_po_opsegu('rowid')(a, sb)};\n")
                    f.write(f"DELETE FROM {t} WHERE {uslov(a, sb)};\n")
                if t in no:
                    za_upis.append((t, uslov(a, nb)))
            if a in stari:
                f.write(f"DELETE FROM {deo.otisci} WHERE akt_id = {sql_lit(a)};\n")
        for t, uslov in za_upis:
            ins(f, t, uslov)
        for a in promenjeni:
            if a in novi:
                ins(f, deo.otisci, f"akt_id = {sql_lit(a)}")
        for t in deo.cele:
            f.write(f"DELETE FROM {t};\n")
            ins(f, t)
    return {"akata": len(novi), "novih": len(novi.keys() - stari.keys()), "uklonjenih": len(stari.keys() - novi.keys()),
            "izmenjenih": sum(1 for a in promenjeni if a in stari and a in novi), "upisa": upisa}


# --------------------------------------------------------------------------- D1

Upit = Callable[[str], "list[dict] | None"]   # SQL → redovi, None ako upit nije uspeo


def otisci_u_d1(upit: Upit, deo: Deo) -> dict[str, tuple[int, dict]] | None:
    """Svi otisci iz D1, stranu po stranu; None ako neka strana nije pročitana."""
    out: dict[str, tuple[int, dict]] = {}
    od = ""
    while True:
        r = upit(f"SELECT akt_id, baza, otisci FROM {deo.otisci} WHERE akt_id > {sql_lit(od)} ORDER BY akt_id LIMIT {STRANA}")
        if r is None:
            return None
        out.update({x["akt_id"]: (int(x["baza"]), json.loads(x["otisci"])) for x in r})
        if len(r) < STRANA:
            return out
        od = r[-1]["akt_id"]


def pripremi(upit: Upit, deo: Deo, build: Path = BUILD) -> Path | None:
    """Fajl sa izmenama, ili None kad je potreban pun upis: baza je prazna, iz starijeg formata ili druge šeme.
    Neuspelo čitanje baze je greška, a ne razlog za (skup) pun upis."""
    tabele = upit(f"SELECT name FROM sqlite_master WHERE name IN ('{deo.meta}', '{deo.otisci}')")
    if tabele is None:
        raise RuntimeError("D1 nije pročitana")
    if len(tabele) < 2:
        print(f"  {deo.ime}: baza nema otiske akata, potreban je pun upis", flush=True)
        return None
    sema = upit(f"SELECT vrednost FROM {deo.meta} WHERE kljuc = 'otisak_seme'")
    if sema is None:
        raise RuntimeError("D1 nije pročitana")
    con = sqlite3.connect(build / f"{deo.ime}.sqlite")
    try:
        nova = con.execute(f"SELECT vrednost FROM {deo.meta} WHERE kljuc = 'otisak_seme'").fetchone()[0]
        if not sema or sema[0]["vrednost"] != nova:
            print(f"  {deo.ime}: šema je promenjena, potreban je pun upis", flush=True)
            return None
        stari = otisci_u_d1(upit, deo)
        if stari is None:
            raise RuntimeError("otisci akata nisu pročitani iz D1")
        izlaz = build / f"{deo.ime}-izmene.sql"
        s = napisi_izmene(con, deo, stari, izlaz)
    finally:
        con.close()
    print(f"  {deo.ime}: novih akata {s['novih']}, izmenjenih {s['izmenjenih']}, uklonjenih {s['uklonjenih']} "
          f"od {s['akata']}; upisanih redova bar {s['upisa']:,} (bez brisanja i unutrašnjih FTS tabela)", flush=True)
    return izlaz


def razlike(upit: Upit, deo: Deo, build: Path = BUILD) -> list[str]:
    """Provera posle upisa: broj redova u svakoj tabeli i otisci svih akata moraju biti kao u lokalnoj bazi."""
    con = sqlite3.connect(build / f"{deo.ime}.sqlite")
    try:
        tabele = [*deo.po_aktu, *deo.cele, deo.otisci] + (["odredbe_fts"] if "odredbe" in deo.po_aktu else [])
        greske = []
        for t in tabele:
            sql = f"SELECT count(*) AS n FROM {t}"
            r = upit(sql)
            ima, treba = (r[0]["n"] if r else None), con.execute(sql).fetchone()[0]
            if ima != treba:
                greske.append(f"{t}: {ima} redova u D1, očekivano {treba}")
        novi = {a: (b, json.loads(o)) for a, b, o in con.execute(f"SELECT akt_id, baza, otisci FROM {deo.otisci}")}
        if otisci_u_d1(upit, deo) != novi:
            greske.append(f"{deo.otisci}: otisci akata se razlikuju")
        return greske
    finally:
        con.close()


def main(argv: list[str]) -> int:
    """Lokalna proba: izmene.py <stari.sqlite> <korpus|vektori> [izlaz.sql] piše razliku do build/<deo>.sqlite."""
    if len(argv) not in (2, 3) or argv[1] not in ("korpus", "vektori"):
        print(main.__doc__, file=sys.stderr)
        return 2
    deo = {"korpus": KORPUS, "vektori": VEKTORI}[argv[1]]
    con, st = sqlite3.connect(BUILD / f"{deo.ime}.sqlite"), sqlite3.connect(argv[0])
    stari = {a: (b, json.loads(o)) for a, b, o in st.execute(f"SELECT akt_id, baza, otisci FROM {deo.otisci}")}
    izlaz = Path(argv[2]) if len(argv) == 3 else BUILD / f"{deo.ime}-izmene.sql"
    print(json.dumps(napisi_izmene(con, deo, stari, izlaz), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
