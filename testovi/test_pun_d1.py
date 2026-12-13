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


def _odgovor(kod=0, changes=0):
    izlaz = json.dumps([{"results": [], "success": True, "meta": {"changes": changes}}])
    return subprocess.CompletedProcess([], kod, stdout=izlaz if kod == 0 else "", stderr="" if kod == 0 else "timeout")


class Brisanje(unittest.TestCase):
    def setUp(self):
        self.deo = Path(tempfile.mkdtemp()) / "korpus.001.sql"
        self.deo.write_text("DROP TABLE IF EXISTS meta;\nDROP TABLE IF EXISTS odredbe;\nCREATE TABLE meta (k);\n",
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
        self.assertEqual(self.naredbe, ["DROP TABLE IF EXISTS meta", "DROP TABLE IF EXISTS odredbe"])

    def test_velika_tabela_se_prazni_u_serijama(self):
        brisanja = iter([50_000, 50_000, 0])
        prvi_drop = {"odredbe": True}

        def odgovori(sql):
            if sql == "DROP TABLE IF EXISTS odredbe" and prvi_drop.pop("odredbe", False):
                return _odgovor(kod=1)
            if sql.startswith("DELETE"):
                return _odgovor(changes=next(brisanja))
            return _odgovor()
        self.assertTrue(self._pokreni(odgovori))
        self.assertEqual(sum(s.startswith("DELETE FROM odredbe") for s in self.naredbe), 3)
        self.assertEqual(self.naredbe[-1], "DROP TABLE IF EXISTS odredbe")


class Ponavljanje(unittest.TestCase):
    def test_deo_se_ponavlja_posle_greske(self):
        d = Path(tempfile.mkdtemp())
        deo = d / "x.001.sql"
        deo.write_text("DROP TABLE IF EXISTS meta;\n", encoding="utf-8")
        uvozi = iter([1, 0])

        def wrangler(args, **kw):
            if "--file" in args:
                return subprocess.CompletedProcess(args, next(uvozi))
            return _odgovor()
        with mock.patch.object(pun_d1, "wrangler", side_effect=wrangler), mock.patch.object(pun_d1.time, "sleep"), \
                mock.patch.object(pun_d1, "bookmark", return_value="bm"), \
                mock.patch.object(pun_d1, "zapisi_povratak", return_value="restore"), \
                mock.patch.object(pun_d1, "podeli", return_value=[deo]):
            self.assertEqual(pun_d1.main(["baza", str(d / "x.sql"), "--remote"]), 0)


if __name__ == "__main__":
    unittest.main()
