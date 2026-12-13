"""Uvoz podzakonskih akata (alati/uvoz_podzakonskih.py): uvod akta, položaj u hijerarhiji i
usklađenost Python ogledala `Polozaj.visiOd` sa Lean definicijom. Bez mreže i bez keša.

Pokretanje: python3 -m unittest testovi.test_podzakonski
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))

import uvoz_podzakonskih as P  # noqa: E402

UVOD_UREDBE = [
    "Na osnovu člana 248. Carinskog zakona („Službeni glasnik RS”, broj 95/18) i člana 42. stav 1. Zakona o Vladi "
    "(„Službeni glasnik RS”, br. 55/05, 71/05 – ispravka, 101/07, 65/08, 16/11, 68/12 – US, 72/12, 7/14 – US, "
    "44/14 i 30/18 – dr. zakon),",
    "Vlada donosi", "UREDBU", "o carinskim povlasticama",
]
NAZIVI = {"carinskog zakona": "carinski-zakon", "zakona o vladi": "zakon-o-vladi",
          "zakona o carinskoj službi": "zakon-o-carinskoj-sluzbi"}


class Uvod(unittest.TestCase):
    def test_donosilac(self):
        self.assertEqual(P.donosilac(UVOD_UREDBE), "Vlada")
        self.assertEqual(P.donosilac(["Na osnovu …", "Kancelarija za javne nabavke donosi", "PRAVILNIK"]),
                         "Kancelarija za javne nabavke")
        self.assertIsNone(P.donosilac(["Na osnovu …", "PRAVILNIK"]))

    def test_genitivi(self):
        self.assertEqual(P.genitivi("Carinski zakon"), ["Carinskog zakona"])
        self.assertEqual(P.genitivi("Zakon o javnim nabavkama"), ["Zakona o javnim nabavkama"])
        self.assertEqual(P.genitivi("Krivični zakonik"), ["Krivičnog zakonika"])

    def test_clanovi_iz_odlomka(self):
        self.assertEqual(P.clanovi_iz_odlomka("Na osnovu člana 6. stav 1, člana 18. st. 4. i 6. tač. 1)–4), "
                                              "čl. 49, 50, 64, člana 152a stav 4. i čl. 81. i 83. "),
                         ["6", "18", "49", "50", "64", "152a", "81", "83"])
        self.assertEqual(P.clanovi_iz_odlomka("čl. 10. do 12."), ["10", "11", "12"])

    def test_osnov_iz_uvoda(self):
        self.assertEqual(P.osnov_iz_uvoda(UVOD_UREDBE, NAZIVI),
                         [{"akt": "carinski-zakon", "clanovi": ["248"]}, {"akt": "zakon-o-vladi", "clanovi": ["42"]}])
        uvod = ["Na osnovu čl. 81. i 83. Zakona o carinskoj službi („Službeni glasnik RS”, broj 95/18), "
                "na predlog direktora Uprave carina,", "Ministar finansija donosi"]
        self.assertEqual(P.osnov_iz_uvoda(uvod, NAZIVI), [{"akt": "zakon-o-carinskoj-sluzbi", "clanovi": ["81", "83"]}])


class Polozaj(unittest.TestCase):
    def test_polozaj_akta(self):
        self.assertEqual(P.polozaj_akta("uredba", "/eli/rep/sgrs/vlada/uredba/2019/38/1", "Vlada"), "uredba")
        self.assertEqual(P.polozaj_akta("odluka", "/eli/rep/sgrs/vlada/odluka/2020/85/1", "Vlada"), "odlukaVlade")
        self.assertEqual(P.polozaj_akta("pravilnik", "/eli/rep/sgrs/ministarstva/pravilnik/2019/42/1",
                                        "Ministar finansija"), "pravilnik")
        self.assertEqual(P.polozaj_akta("pravilnik", "/eli/rep/sgrs/drugidrzavniorganiorganizacije/pravilnik/2020/93/1",
                                        "Kancelarija za javne nabavke"), "pravilnik")
        self.assertEqual(P.polozaj_akta("odluka", "/eli/rep/sgrs/narodnabanka/odluka/2020/1/1",
                                        "Izvršni odbor Narodne banke Srbije"), "opstiAktRegulatora")
        # EU uredba koju objavljuje ministarstvo i odluka javnog preduzeća: položaj nije pouzdan
        self.assertIsNone(P.polozaj_akta("uredba", "/eli/rep/sgrs/ministarstva/uredba/2026/101/1", None))
        self.assertIsNone(P.polozaj_akta("odluka", "/eli/rep/sgrs/drugeorganizacije/odluka/2025/87/1",
                                         "Nadzorni odbor Javnog preduzeća „Službeni glasnik”"))

    def test_visi_od_isto_kao_lean(self):
        """Python `visi_od` daje isto što i `Polozaj.visiOd` iz Akt.lean za sve republičke položaje."""
        lean = (ROOT / "lean" / "SerbianLaw" / "Osnove" / "Akt.lean").read_text(encoding="utf-8")
        telo = lean.split("def visiOd : Polozaj → Polozaj → Bool", 1)[1].split("\ndef ", 1)[0]
        grane, cekaju = [], []
        for red in telo.splitlines():
            m = re.match(r"\| (\S+?), (\S+?)(?: => (true|false|.+))?$", red.strip())
            if not m:
                continue
            cekaju.append((m.group(1), m.group(2)))
            if m.group(3):
                vrednost = m.group(3) == "true" if m.group(3) in ("true", "false") else None
                grane += [(a, b, vrednost) for a, b in cekaju]
                cekaju = []

        def lean_visi(a: str, b: str) -> bool:
            for pa, pb, v in grane:
                if pa in ("_", "." + a) and pb in ("_", "." + b):
                    return bool(v)
            raise AssertionError(f"nema grane za {a}, {b}")

        self.assertTrue(grane)
        for a in P.POLOZAJI:
            for b in P.POLOZAJI:
                self.assertEqual(P.visi_od(a, b), lean_visi(a, b), (a, b))


class Korpus(unittest.TestCase):
    def test_uvezeni_akti_imaju_osnov_u_visem_aktu(self):
        akti = list((ROOT / "propisi" / "podzakonski").glob("**/meta.json"))
        for m in akti:
            meta = json.loads(m.read_text(encoding="utf-8"))
            self.assertIn("osnov_donosenja", meta, m)
            self.assertTrue(any(o["akt"] for o in meta["osnov_donosenja"]), m)


if __name__ == "__main__":
    unittest.main()
