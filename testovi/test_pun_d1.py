"""Punjenje D1 u delovima (mcp/skripte/pun_d1.py) bez Cloudflare-a: wrangler je zamenjen.

Pokretanje: python3 -m unittest discover -s testovi
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mcp" / "skripte"))

import pun_d1  # noqa: E402


def _odgovor(kod=0, changes=0, rezultati=None):
    izlaz = json.dumps([{"results": rezultati or [], "success": True, "meta": {"changes": changes}}])
    return subprocess.CompletedProcess([], kod, stdout=izlaz if kod == 0 else "", stderr="" if kod == 0 else "timeout")


class Brisanje(unittest.TestCase):
    def setUp(self):
        self.deo = Path(tempfile.mkdtemp()) / "korpus.001.sql"
        self.deo.write_text("DROP TABLE IF EXISTS meta;\nDROP TABLE IF EXISTS odredbe;\nDROP TABLE IF EXISTS odredbe_fts;\n"
                            "CREATE TABLE meta (k);\nCREATE VIRTUAL TABLE odredbe_fts USING fts5(\n  tekst, content=''\n);\n",
                            encoding="utf-8")
        self.naredbe = []

    def _pokreni(self, odgovori):
        def wrangler(args, **kw):
            self.naredbe.append(args[args.index("--command") + 1])
            return odgovori(args[args.index("--command") + 1])
        with mock.patch.object(pun_d1, "wrangler", side_effect=wrangler), mock.patch.object(pun_d1.time, "sleep"):
            return pun_d1.obrisi_tabele("baza", self.deo)

    def test_drop_jedna_po_jedna(self):
        self.assertTrue(self._pokreni(lambda sql: _odgovor()))
        self.assertEqual(self.naredbe, ["DROP TABLE IF EXISTS meta", "DROP TABLE IF EXISTS odredbe",
                                        "DROP TABLE IF EXISTS odredbe_fts"])

    def test_velika_tabela_se_prazni_u_serijama(self):
        brisanja = iter([50_000, 50_000, 0])
        prvi_drop = {"odredbe": True}

        def odgovori(sql):
            if sql == "DROP TABLE IF EXISTS odredbe" and prvi_drop.pop("odredbe", False):
                return _odgovor(kod=1)
            if sql.startswith("SELECT"):
                return _odgovor(rezultati=[{"ima": 1}])
            if sql.startswith("DELETE"):
                return _odgovor(changes=next(brisanja))
            return _odgovor()
        self.assertTrue(self._pokreni(odgovori))
        self.assertEqual(sum(s.startswith("DELETE FROM odredbe") for s in self.naredbe), 3)
        self.assertIn("DROP TABLE IF EXISTS odredbe", self.naredbe[-2])

    def test_fts_bez_sadrzaja_se_prazni_sa_delete_all(self):
        prvi_drop = {"odredbe_fts": True}

        def odgovori(sql):
            if sql == "DROP TABLE IF EXISTS odredbe_fts" and prvi_drop.pop("odredbe_fts", False):
                return _odgovor(kod=1)
            if sql.startswith("SELECT"):
                return _odgovor(rezultati=[{"ima": 1}])
            return _odgovor()
        self.assertTrue(self._pokreni(odgovori))
        self.assertIn("INSERT INTO odredbe_fts(odredbe_fts) VALUES('delete-all')", self.naredbe)
        self.assertFalse(any(s.startswith("DELETE FROM odredbe_fts") for s in self.naredbe))
        self.assertEqual(self.naredbe[-1], "DROP TABLE IF EXISTS odredbe_fts")

    def test_drop_uspeo_na_serveru_uprkos_gresci(self):
        prvi_drop = {"meta": True}

        def odgovori(sql):
            if sql == "DROP TABLE IF EXISTS meta" and prvi_drop.pop("meta", False):
                return _odgovor(kod=1)
            return _odgovor()  # SELECT iz sqlite_master: tabele više nema
        self.assertTrue(self._pokreni(odgovori))
        self.assertFalse(any(s.startswith("DELETE") for s in self.naredbe))

    def test_neocekivan_izlaz_je_neuspeh(self):
        def odgovori(sql):
            return subprocess.CompletedProcess([], 0, stdout="nema json-a", stderr="")
        self.assertFalse(self._pokreni(odgovori))


class Punjenje(unittest.TestCase):
    """main(): bookmark pre punjenja, ponavljanje dela, povratak na grešku, lokalno bez bookmark-a."""

    def setUp(self):
        d = Path(tempfile.mkdtemp())
        self.fajl = d / "x.sql"
        self.delovi = [d / "x.001.sql", d / "x.002.sql"]
        for deo in self.delovi:
            deo.write_text("DROP TABLE IF EXISTS meta;\n", encoding="utf-8")
        self.pozivi = []

    def _main(self, argv, uvozi, bm="bm"):
        uvozi = iter(uvozi)

        def wrangler(args, **kw):
            self.pozivi.append(args)
            if "--file" in args:
                return subprocess.CompletedProcess(args, next(uvozi))
            if "restore" in args:
                return subprocess.CompletedProcess(args, 0)
            return _odgovor()
        bookmark = mock.Mock(return_value=bm) if bm else mock.Mock(side_effect=SystemExit("nema"))
        with mock.patch.object(pun_d1, "wrangler", side_effect=wrangler), mock.patch.object(pun_d1.time, "sleep"), \
                mock.patch.object(pun_d1, "bookmark", bookmark), \
                mock.patch.object(pun_d1, "zapisi_povratak", return_value="restore"), \
                mock.patch.object(pun_d1, "podeli", return_value=self.delovi):
            return pun_d1.main(argv)

    def uvozi(self):
        return [a for a in self.pozivi if "--file" in a]

    def test_deo_se_ponavlja_posle_greske(self):
        self.assertEqual(self._main(["baza", str(self.fajl), "--remote"], [1, 0, 0]), 0)
        self.assertEqual([a[a.index("--file") + 1] for a in self.uvozi()],
                         [str(self.delovi[0])] * 2 + [str(self.delovi[1])])

    def test_brisanje_pre_prvog_dela(self):
        self._main(["baza", str(self.fajl), "--remote"], [0, 0])
        prvi_uvoz = next(i for i, a in enumerate(self.pozivi) if "--file" in a)
        self.assertTrue(any("DROP TABLE IF EXISTS meta" in a for a in self.pozivi[:prvi_uvoz]))

    def test_greska_posle_svih_pokusaja_vraca_bazu(self):
        self.assertEqual(self._main(["baza", str(self.fajl), "--remote", "--vrati-na-gresku"], [0, 1, 1, 1]), 1)
        self.assertEqual(len(self.uvozi()), 4)
        self.assertEqual(self.pozivi[-1][:3], ["d1", "time-travel", "restore"])
        self.assertIn("--bookmark=bm", self.pozivi[-1])

    def test_bez_vrati_na_gresku_nema_povratka(self):
        self.assertEqual(self._main(["baza", str(self.fajl), "--remote"], [1, 1, 1]), 1)
        self.assertFalse(any("restore" in a for a in self.pozivi))

    def test_bez_bookmarka_nema_punjenja(self):
        with self.assertRaises(SystemExit):
            self._main(["baza", str(self.fajl), "--remote"], [], bm=None)
        self.assertEqual(self.pozivi, [])

    def test_lokalno_bez_bookmarka_i_brisanja(self):
        self.assertEqual(self._main(["baza", str(self.fajl), "--lokalno"], [0, 0]), 0)
        self.assertEqual(len(self.pozivi), 2)
        self.assertTrue(all("--local" in a and "--remote" not in a for a in self.pozivi))


if __name__ == "__main__":
    unittest.main()
