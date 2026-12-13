"""Provera pokrivenosti registar ↔ propisi/ (alati/proveri_korpus.py) i razdvajanje spojenih članova
(alati/uvoz_zakona.py), bez mreže i bez keša.

Pokretanje: python3 -m unittest discover -s testovi
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))

import proveri_korpus  # noqa: E402
import uvoz_zakona  # noqa: E402


def _akt(id_, vrsta="zakon", pokrivenost="tekst", guid=None):
    return {"id": id_, "vrsta": vrsta, "pokrivenost": pokrivenost, "izvori": {"pis": {"guid": guid or id_ + "-g"}}}


class Pokrivenost(unittest.TestCase):
    def _koren(self, akti, izostavljeni):
        d = Path(tempfile.mkdtemp())
        (d / "registar").mkdir()
        (d / "registar" / "akti.jsonl").write_text("".join(json.dumps(a) + "\n" for a in akti), encoding="utf-8")
        (d / "registar" / "izostavljeni-akti.json").write_text(json.dumps(izostavljeni), encoding="utf-8")
        return d

    def test_zakon_sa_tekstom_mora_biti_u_korpusu_ili_izostavljen(self):
        koren = self._koren([_akt("a"), _akt("b"), _akt("c"), _akt("d", vrsta="uredba"),
                             _akt("e", pokrivenost="pdf"), _akt("f", guid="pilot-guid")],
                            {"c": {"kod": "ponovljeni_brojevi_clanova"}})
        greske = proveri_korpus.proveri_pokrivenost(koren, {"a", "pilot-guid"})
        self.assertEqual(len(greske), 1, greske)
        self.assertIn("pokrivenost: b ", greske[0])

    def test_izostavljen_a_u_korpusu_je_greska(self):
        koren = self._koren([_akt("a")], {"a": {"kod": "nema_clanova"}})
        greske = proveri_korpus.proveri_pokrivenost(koren, {"a"})
        self.assertEqual(len(greske), 1)
        self.assertIn("spisku izostavljenih", greske[0])

    def test_pravi_registar_i_korpus_su_uskladjeni(self):
        u_korpusu = set()
        for m in (ROOT / "propisi").glob("**/meta.json"):
            meta = json.loads(m.read_text(encoding="utf-8"))
            u_korpusu |= {meta["id"], (meta.get("izvor") or {}).get("pis_guid")} - {None}
        self.assertEqual(proveri_korpus.proveri_pokrivenost(ROOT, u_korpusu), [])


class SpojeniClanovi(unittest.TestCase):
    def test_razdvaja_zaglavlja_i_opsege(self):
        t = "ЗАКОН о избеглицама Члан 1. Лицима која … Члан 2. Збрињавање … Чл. 1. до 80. Престали су"
        self.assertEqual(uvoz_zakona.razdvoji_spojene_clanove(t).split("\n"),
                         ["ЗАКОН о избеглицама", "Члан 1.", "Лицима која …", "Члан 2.", "Збрињавање …",
                          "Чл. 1. до 80.", "Престали су"])

    def test_upucivanje_malim_slovom_se_ne_deli(self):
        t = "у складу са чланом 5. овог закона и члана 3. став 1."
        self.assertEqual(uvoz_zakona.razdvoji_spojene_clanove(t), t)



class Zaglavlje(unittest.TestCase):
    def test_naziv_glasnik_i_naslov_u_posebnim_redovima(self):
        t = ("Редакцијски пречишћен текст ЗАКОН о обележавању дана жалости „Службени гласник РС“, бр. 101 од "
             "21. новембра 2005, 30 од 7. маја 2010. Уводна одредба\nЧлан 1.\nТекст.")
        self.assertEqual(uvoz_zakona.razdvoji_spojene_clanove(t).split("\n"), [
            "Редакцијски пречишћен текст", "ЗАКОН о обележавању дана жалости",
            "„Службени гласник РС“, бр. 101 од 21. новембра 2005, 30 од 7. маја 2010.",
            "Уводна одредба", "Члан 1.", "Текст."])

if __name__ == "__main__":
    unittest.main()
