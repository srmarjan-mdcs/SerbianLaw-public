"""Objava samo izmenjenih akata (mcp/skripte/izmene.py): razlika mora dati istu bazu kao pun upis.

Pokretanje: python3 -m unittest discover -s testovi
"""
from __future__ import annotations

import json
import re
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mcp" / "skripte"))

import izmene  # noqa: E402
from izgradi_indeks import SEMA  # noqa: E402
from izmene import KORPUS, OPSEG, Otisci, baze_akata, fts_red, naredbe_ins, otisak_seme  # noqa: E402


def napravi(putanja: Path, akti: dict[str, list[str]], sema: str = "s1") -> None:
    """Mala baza u pravoj šemi: akt → tekstovi stavova (po jedan član sa jednim stavom)."""
    putanja.unlink(missing_ok=True)
    con = sqlite3.connect(putanja)
    con.executescript(SEMA)
    baze, ot = baze_akata(akti), Otisci()

    def ins(tabela, akt, red):
        con.execute(f"INSERT INTO {tabela} VALUES ({','.join('?' * len(red))})", red)
        ot.dodaj(akt, tabela, red)
    for a, tekstovi in akti.items():
        ins("akti", a, (a, a, a, None, "zakon", 3) + (None,) * 10)
        for i, t in enumerate(tekstovi):
            o, rb = f"{a}/cl-{i + 1}/st-1", baze[a] + i
            ins("odredbe", a, (rb, o, a, f"{a}/cl-{i + 1}", "stav", str(i + 1), 1, None, None, "Naslov", None, t, None, None))
            con.execute("INSERT INTO odredbe_fts(rowid, tekst, naslov) VALUES (?,?,?)", fts_red(rb, t, "Naslov", None))
            ins("verzije", a, (o, "1/2026", None, 0, None, None, t, None))
            ins("upucivanja", a, (o, None, None, None, None, None, t[:5], "spoljni"))
    con.executemany("INSERT INTO otisci_akata VALUES (?,?,?)", ot.redovi(baze))
    con.executemany("INSERT INTO meta VALUES (?,?)", [("otisak_seme", sema), ("izgradjeno", str(putanja))])
    con.commit()
    con.close()


def sadrzaj(con: sqlite3.Connection) -> dict:
    tabele = [*KORPUS.po_aktu, *KORPUS.cele, KORPUS.otisci]
    return {t: sorted(con.execute(f"SELECT * FROM {t}").fetchall(), key=repr) for t in tabele}


def pretraga(con: sqlite3.Connection, rec: str) -> list[str]:
    return sorted(r[0] for r in con.execute(
        "SELECT o.id FROM odredbe_fts f JOIN odredbe o ON o.rb = f.rowid WHERE odredbe_fts MATCH ?", (rec,)))


STARI = {"zakon-a": ["jabuka prva", "jabuka druga"], "zakon-b": ["kruska"], "zakon-b-dodatak": ["dunja"], "zakon-c": ["sljiva"]}
NOVI = {"zakon-a": ["jabuka prva", "novi stav", "jabuka druga"], "zakon-b-dodatak": ["dunja"], "zakon-c": ["sljiva"], "zakon-aa": ["malina's; \nred"]}


class Razlika(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.d1 = self.d / "d1.sqlite"
        napravi(self.d1, STARI)
        self.con = sqlite3.connect(self.d1)
        self.con.row_factory = sqlite3.Row
        self.addCleanup(self.con.close)

    def upit(self, sql):
        return [dict(r) for r in self.con.execute(sql)]

    def _objavi(self, akti, sema="s1"):
        napravi(self.d / "korpus.sqlite", akti, sema)
        return izmene.pripremi(self.upit, KORPUS, self.d)

    def test_isto_kao_pun_upis(self):
        sql = self._objavi(NOVI).read_text(encoding="utf-8")
        self.assertTrue(izmene.razlike(self.upit, KORPUS, self.d))  # pre upisa se razlikuju
        self.con.executescript(sql)
        self.assertEqual(izmene.razlike(self.upit, KORPUS, self.d), [])
        self.con.row_factory = None
        nova = sqlite3.connect(self.d / "korpus.sqlite")
        self.assertEqual(sadrzaj(self.con), sadrzaj(nova))
        for rec in ("jabuka", "kruska", "dunja", "sljiva", "malina", "novi", "naslov"):
            self.assertEqual(pretraga(self.con, rec), pretraga(nova, rec), rec)
        self.assertEqual(pretraga(self.con, "kruska"), [])
        nova.close()

    def test_neizmenjeni_akti_se_ne_diraju(self):
        sql = self._objavi(NOVI).read_text(encoding="utf-8")
        self.assertNotIn("dunja", sql)
        self.assertNotIn("sljiva", sql)
        self.assertNotIn("DROP", sql)

    def test_bez_izmena_upisuje_samo_male_tabele(self):
        sql = self._objavi(STARI).read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"^INSERT INTO (\w+)", sql, re.M)), {"meta"})

    def test_prazna_baza_stari_format_i_druga_sema_traze_pun_upis(self):
        self.assertIsNone(self._objavi(NOVI, sema="s2"))
        self.con.execute("DROP TABLE otisci_akata")
        self.assertIsNone(self._objavi(NOVI))

    def test_neuspelo_citanje_nije_razlog_za_pun_upis(self):
        napravi(self.d / "korpus.sqlite", NOVI)
        with self.assertRaises(RuntimeError):
            izmene.pripremi(lambda sql: None, KORPUS, self.d)

    def test_otisci_se_citaju_po_stranama(self):
        svi = izmene.otisci_u_d1(self.upit, KORPUS)
        self.addCleanup(setattr, izmene, "STRANA", izmene.STRANA)
        for izmene.STRANA in (1, 2, 4):
            self.assertEqual(izmene.otisci_u_d1(self.upit, KORPUS), svi)
        self.assertEqual(set(svi), set(STARI))


class RedniBrojevi(unittest.TestCase):
    def test_ne_zavise_od_ostalih_akata(self):
        a, b = baze_akata(STARI), baze_akata(NOVI)
        for akt in STARI.keys() & NOVI.keys():
            self.assertEqual(a[akt], b[akt])

    def test_razliciti_i_tacni_u_javascriptu(self):
        ids = [p.parent.name for p in (ROOT / "propisi").glob("**/meta.json")]
        baze = baze_akata(ids)
        self.assertEqual(len(set(baze.values())), len(set(ids)))
        self.assertLessEqual(max(baze.values()) + OPSEG, 2 ** 53)


class Naredbe(unittest.TestCase):
    def test_dug_red_se_upisuje_u_delovima(self):
        tekst = "š'" * 60_000
        n = list(naredbe_ins("t", ["rb", "tekst"], [(1, "a"), (7, tekst), (8, "b")]))
        self.assertTrue(all(len(x.encode()) < 100_000 for x in n))
        con = sqlite3.connect(":memory:")
        con.execute("CREATE TABLE t (rb INTEGER PRIMARY KEY, tekst TEXT)")
        con.executescript("\n".join(n))
        self.assertEqual(con.execute("SELECT * FROM t").fetchall(), [(1, "a"), (7, tekst), (8, "b")])

    def test_sve_tabele_seme_su_pokrivene(self):
        # nova tabela u šemi mora u izmene.KORPUS, inače je objava izmena ne bi upisala
        tabele = set(re.findall(r"^CREATE (?:VIRTUAL )?TABLE (\w+)", SEMA, re.M))
        self.assertEqual(tabele, {*KORPUS.po_aktu, *KORPUS.cele, KORPUS.otisci, "odredbe_fts"})
        self.assertEqual(len(otisak_seme(SEMA)), 16)


if __name__ == "__main__":
    unittest.main()
