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
        for red, ocekivano in [
                ("Ministar za rad, zapošljavanje, boračka i socijalna pitanja donosi",
                 "Ministar za rad, zapošljavanje, boračka i socijalna pitanja"),
                ("Upravni odbor Republičkog fonda za penzijsko i invalidsko osiguranje, na sednici održanoj "
                 "26. maja 2021. godine, doneo je", "Upravni odbor Republičkog fonda za penzijsko i invalidsko osiguranje"),
                ("Ministar finansija i ministar zdravlja sporazumno donose", "Ministar finansija i ministar zdravlja"),
                ("Poverenik za zaštitu ravnopravnosti, uz saglasnost Narodne skupštine, donosi",
                 "Poverenik za zaštitu ravnopravnosti")]:
            self.assertEqual(P.donosilac(["Na osnovu …", red, "PRAVILNIK"]), ocekivano)
        # red koji se završava zarezom nastavlja se u sledećem
        self.assertEqual(P.donosilac(["Komisija za hartije od vrednosti, na 5. sednici, kojom je predsedavao X,",
                                      "donosi"]), "Komisija za hartije od vrednosti")

    def test_genitivi(self):
        self.assertEqual(P.genitivi("Carinski zakon"), ["Carinskog zakona"])
        self.assertEqual(P.genitivi("Zakon o javnim nabavkama"), ["Zakona o javnim nabavkama"])
        self.assertEqual(P.genitivi("Krivični zakonik"), ["Krivičnog zakonika"])

    def test_clanovi_iz_odlomka(self):
        self.assertEqual(P.clanovi_iz_odlomka("Na osnovu člana 6. stav 1, člana 18. st. 4. i 6. tač. 1)–4), "
                                              "čl. 49, 50, 64, člana 152a stav 4. i čl. 81. i 83. "),
                         ["6", "18", "49", "50", "64", "152a", "81", "83"])
        self.assertEqual(P.clanovi_iz_odlomka("čl. 10. do 12."), ["10", "11", "12"])
        # greška u kucanju ne pravi hiljade članova: ostaju samo krajevi
        self.assertEqual(P.clanovi_iz_odlomka("čl. 10–2025"), ["10", "2025"])

    def test_osnov_iz_uvoda(self):
        self.assertEqual(P.osnov_iz_uvoda(UVOD_UREDBE, NAZIVI),
                         [{"akt": "carinski-zakon", "clanovi": ["248"]}, {"akt": "zakon-o-vladi", "clanovi": ["42"]}])
        uvod = ["Na osnovu čl. 81. i 83. Zakona o carinskoj službi („Službeni glasnik RS”, broj 95/18), "
                "na predlog direktora Uprave carina,", "Ministar finansija donosi"]
        self.assertEqual(P.osnov_iz_uvoda(uvod, NAZIVI), [{"akt": "zakon-o-carinskoj-sluzbi", "clanovi": ["81", "83"]}])
        # više redova zaglavlja pre „Na osnovu …“
        dugo = ["MINISTARSTVO FINANSIJA", "Uprava carina", "Prečišćen tekst", "Napomena redakcije"] + UVOD_UREDBE
        self.assertEqual(P.osnov_iz_uvoda(dugo, NAZIVI)[0], {"akt": "carinski-zakon", "clanovi": ["248"]})


class PotpisIPrilozi(unittest.TestCase):
    def test_potpis_i_tabela_posle_poslednjeg_clana_nisu_stavovi(self):
        import ingest
        tekst = "\n".join([
            "PRAVILNIK", "o probi", "Član 1.", "Ovim pravilnikom uređuje se proba.",
            "Član 2.", "Ovaj pravilnik stupa na snagu osmog dana.",
            "Broj 110-00-123/2025-01", "U Beogradu, 23. decembra 2025. godine", "Ministar,", "Ime Prezime, s.r.",
            "Prilog 1", "Šifra", "GC34-8", "Opis"])
        doc = ingest.parse(tekst)
        self.assertEqual([len(c["stavovi"]) for c in doc["clanovi"]], [1, 1])
        self.assertEqual(doc["prilozi"][0]["posle_clana"], "2")
        self.assertEqual(doc["prilozi"][0]["tekst"][:2], ["Broj 110-00-123/2025-01", "U Beogradu, 23. decembra 2025. godine"])
        self.assertIn("GC34-8", doc["prilozi"][0]["tekst"])

    def test_potpis_ugovora_usred_zakona_ostaje(self):
        import ingest
        tekst = "\n".join([
            "ZAKON", "o potvrđivanju ugovora", "Član 1.", "Potvrđuje se ugovor.", "Član 2.", "Tekst ugovora.",
            "U Beogradu, 10. septembra 2021. godine", "BANKA:", "Član 3.", "Ovaj zakon stupa na snagu."])
        doc = ingest.parse(tekst)
        self.assertNotIn("prilozi", doc)
        self.assertEqual(len(doc["clanovi"][1]["stavovi"]), 3)

    def test_recenica_sa_mestom_i_datumom_u_clanu_ne_sece_akt(self):
        import ingest
        tekst = "\n".join([
            "PRAVILNIK", "o probi", "Član 1.", "Ovim pravilnikom uređuje se registar.",
            "U Beogradu, 20. oktobra 2020. godine, na osnovu odluke Vlade, osnovan je registar.",
            "Član 2.", "Ovaj pravilnik stupa na snagu osmog dana.",
            "U Beogradu, 23. decembra 2025. godine", "Ministar,", "Ime Prezime, s.r."])
        doc = ingest.parse(tekst, podzakonski=True)
        self.assertEqual([c["broj"] for c in doc["clanovi"]], ["1", "2"])
        self.assertEqual(doc["prilozi"][0]["posle_clana"], "2")



class UvodIzTeksta(unittest.TestCase):
    def test_do_prvog_clana(self):
        t = "Na osnovu člana 42. Zakona o Vladi\nVlada donosi\nUREDBU\nČlan 1.\nTekst."
        self.assertEqual(P.uvod_iz_teksta(t), ["Na osnovu člana 42. Zakona o Vladi", "Vlada donosi", "UREDBU"])

    def test_akt_bez_clanova(self):
        t = "\n".join(["Na osnovu člana 42. Zakona o Vladi", "Vlada donosi", "ODLUKU"] + [f"{i}. Tačka" for i in range(60)])
        self.assertEqual(len(P.uvod_iz_teksta(t)), P.MAX_REDOVA_UVODA)

    def test_prilog_bez_potpisa_posle_zavrsnog_clana(self):
        import ingest
        izv = (ROOT / "propisi/podzakonski/javni-prihodi/uredba-o-blizim-uslovima-kriterijumima-i-elementima-za-"
               "pausalno-oporezivanje-obveznika-por/izvorni.txt")
        if not izv.exists():
            self.skipTest("akt nije u korpusu")
        tekst = izv.read_text(encoding="utf-8")
        doc = ingest.parse(tekst, podzakonski=True)
        self.assertEqual(len(doc["clanovi"][-1]["stavovi"]), 1)  # samostalni čl. 3; ranije 2.456 stavova
        self.assertEqual(doc["prilozi"][-1]["tekst"][0], "PRILOG 1")
        zakon = ingest.parse(tekst)  # zakon: naslov priloga bez potpisa ostaje u članu (kao do sada)
        self.assertIn("PRILOG 1", [s["tekst"] for s in zakon["clanovi"][-1]["stavovi"]])

class Polozaj(unittest.TestCase):
    def test_polozaj_akta(self):
        self.assertEqual(P.polozaj_akta("pravilnik", "", "Savet Regulatornog tela za elektronske komunikacije i "
                                        "poštanske usluge"), "opstiAktRegulatora")
        self.assertEqual(P.polozaj_akta("pravilnik", "", "Direktor Nacionalne akademije za javnu upravu"), "pravilnik")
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


class OsnovVanKorpusa(unittest.TestCase):
    def test_recenica_osnova(self):
        uvod = ["Na osnovu člana 18. stav 4. Zakona o unutrašnjim poslovima („Službeni glasnik RS“, br. 44/91)",
                "Ministar unutrašnjih poslova donosi"]
        self.assertEqual(P.recenica_osnova(uvod), uvod[0])
        self.assertIsNone(P.recenica_osnova(["Vlada donosi"]))


class Korpus(unittest.TestCase):
    def test_uvezeni_akti_imaju_osnov(self):
        """Osnov je akt iz korpusa, akt van korpusa (naziv) ili je izričito označeno da nije poznat."""
        akti = list((ROOT / "propisi" / "podzakonski").glob("**/meta.json"))
        for m in akti:
            meta = json.loads(m.read_text(encoding="utf-8"))
            self.assertIn("osnov_donosenja", meta, m)
            poznat = any(o["akt"] or o.get("naziv") for o in meta["osnov_donosenja"])
            oznaceno = "osnov_nepoznat" in {p["kod"] for p in meta.get("problem", [])}
            self.assertNotEqual(poznat, oznaceno, m)


if __name__ == "__main__":
    unittest.main()
