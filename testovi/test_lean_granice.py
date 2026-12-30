"""Granice i nadležnosti u Lean-u (alati/lean_brojcani.py, alati/lean_nadleznosti.py): smer, primer i ažurnost."""
from __future__ import annotations

import json
import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
import kandidati_korpus as kk  # noqa: E402
import lean_brojcani as lb  # noqa: E402


def g(tekst: str, izbor: dict | None = None):
    kljucevi = list(kk.kolicine(tekst))
    return lb.granica(tekst, kljucevi[0], izbor)


class TestGranica(unittest.TestCase):
    def test_smer(self):
        for tekst, smer in (("prigovor se podnosi u roku od 15 dana od dana prijema odluke.", "najvise"),
                            ("rok ne može biti kraći od osam dana od dana oglašavanja.", "najmanje"),
                            ("naknada iznosi najmanje 65% prosečne zarade.", "najmanje"),
                            ("naknada u visini do 65% prosečne zarade.", "najvise"),
                            ("imovina od 30% ili više od knjigovodstvene vrednosti.", "najmanje"),
                            ("naknada u visini od 70% prosečne zarade.", "tacno")):
            self.assertEqual(g(tekst)["smer"], smer, tekst)

    def test_nejasan_smer_se_ne_pogadja(self):
        self.assertIsNone(g("konkurs traje 15 dana od dana oglašavanja."))

    def test_izbor_mora_da_postoji_u_tekstu(self):
        with self.assertRaises(ValueError):
            g("prigovor se podnosi u roku od 15 dana od dana prijema odluke.", {"smer": "najvise", "vrednosti": [16]})

    def test_primer(self):
        rok = lambda n: {"smer": "najvise", "vrednosti": [n * 16], "jed": "dan"}  # noqa: E731
        p = lb.uporedi(rok(15), rok(8))
        self.assertEqual((p["odnos"], p["primer"]["tekst"], p["primer"]["dopusta"]), ("druga-uklopljena", "9 dana", "prva"))
        p = lb.uporedi(rok(8), rok(15))
        self.assertEqual((p["odnos"], p["primer"]["dopusta"]), ("prva-uklopljena", "druga"))
        self.assertIsNone(lb.uporedi(rok(8), rok(8)))

    def test_oblik_jedinice(self):
        self.assertEqual([lb.broj_sa_jedinicom(Fraction(n), "godina") for n in (1, 4, 12, 16, 21)],
                         ["1 godina", "4 godine", "12 godina", "16 godina", "21 godina"])


class TestRegistri(unittest.TestCase):
    def test_primer_vazi(self):
        """Primer iz registra zaista zadovoljava jednu granicu, a drugu ne (isto dokazuje Lean)."""
        parovi = json.loads((ROOT / "kolizije" / "lean-brojcani.json").read_text(encoding="utf-8"))["parovi"]
        sa = [p for p in parovi if "granice" in p]
        self.assertGreaterEqual(len(sa), 30)
        for p in sa:
            gr = p["granice"]
            x, sme = gr["primer"]["vrednost"], gr["primer"]["dopusta"]
            self.assertTrue(lb.dopusta(gr[sme], x), p["id"])
            self.assertFalse(lb.dopusta(gr["druga" if sme == "prva" else "prva"], x), p["id"])

    def test_svaka_brojcana_kolizija_ima_primer(self):
        parovi = json.loads((ROOT / "kolizije" / "lean-brojcani.json").read_text(encoding="utf-8"))["parovi"]
        self.assertEqual([p["id"] for p in parovi if p["ocena"] == "kolizija" and "granice" not in p], [])

    def test_nadleznosti_disjunktne(self):
        parovi = json.loads((ROOT / "kolizije" / "lean-nadleznosti.json").read_text(encoding="utf-8"))["parovi"]
        self.assertTrue(parovi)
        for p in parovi:
            self.assertFalse(set(p["prva"]["organi"]) & set(p["druga"]["organi"]), p["id"])


if __name__ == "__main__":
    unittest.main()
