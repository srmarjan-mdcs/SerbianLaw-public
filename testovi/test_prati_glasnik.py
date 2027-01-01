"""Testovi bez mreže za `alati/prati_glasnik.py` i `alati/istorija.py`."""
from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "alati"))

import istorija  # noqa: E402
import prati_glasnik as pg  # noqa: E402


def red(guid, glasnik, naziv="Закон о нечему", oblast=1, hier="1", href=None):
    return {"guid": guid, "href": href or f"x/viewAct/{guid}", "hijerarhija": hier, "vrsta": "Закон",
            "naziv": naziv, "glasnik": glasnik, "oblast_id": oblast, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ"]}


def akt(verzija, clanovi):
    return {"akt": "z", "verzija": verzija, "clanovi": [
        {"id": f"z/cl-{b}", "broj": b, "naslov": None,
         "stavovi": [{"id": f"z/cl-{b}/st-{i}", "tekst": t, "tacke": []} for i, t in enumerate(st, 1)]}
        for b, st in clanovi.items()]}


class Popis(unittest.TestCase):
    def test_brojevi(self):
        self.assertEqual(pg.brojevi(["47/2023-3", "129/2026-24", "129/2026-30", "bez broja"]), ["47/2023", "129/2026"])

    def test_godina_sa_cifrom_viska(self):  # stvarne greške u registru PIS-a
        self.assertEqual(pg.brojevi(["66/23020-10", "124/20026-6", "82/20269-11", "75/20232-3"]),
                         ["66/2020", "124/2026", "82/2026", "75/2023"])

    def test_provera_novog_broja(self):
        def izlaz(akti):
            klijent = mock.Mock()
            klijent.zahtev.return_value = mock.Mock(status=200, json=lambda: akti)
            with mock.patch.object(pg, "_klijent", return_value=klijent), mock.patch("builtins.print"), \
                    mock.patch.object(pg.pis, "ucitaj_jsonl", return_value=[red("a", ["129/2026-5"])]):
                return pg.provera(Path("kes"))
        self.assertEqual(izlaz([{"name": "Уредба: 129/2026-5"}]), 0)
        self.assertEqual(izlaz([{"name": "Уредба: 129/2026-5"}, {"name": "Одлука: 130/2026-1"}]), 10)
        self.assertEqual(izlaz([]), 3)  # prazna lista ne znači da nema novog broja

    def test_poredjenje(self):
        stari = [red("a", ["1/2020-3"]), red("a", ["1/2020-3"], oblast=2), red("b", ["2/2020-3"]), red("c", ["3/2020-1"])]
        novi = [red("a", ["1/2020-3", "129/2026-5"]), red("a", ["1/2020-3", "129/2026-5"], oblast=2),
                red("b", ["2/2020-4"]), red("d", ["129/2026-9"]), red(None, ["129/2026-1"], href="x/viewPdf/7")]
        r = pg.uporedi_popise(stari, novi)
        self.assertEqual([(a["guid"], a["brojevi"]) for a in r["izmenjeni"]], [("a", ["129/2026"])])  # jednom, bez promene strane
        self.assertEqual([a["guid"] for a in r["novi"]], ["d", None])
        self.assertEqual([a["guid"] for a in r["uklonjeni"]], ["c"])
        self.assertEqual(pg.najnoviji_broj(novi), "129/2026")

    def test_akt_koji_ceka_ponovo_se_nalazi(self):
        stari = [red("a", ["1/2020-3"]), red("b", ["2/2020-3"])]
        novi = [red("a", ["1/2020-3", "129/2026-5"]), red("b", ["2/2020-3", "128/2026-5"]), red("d", ["129/2026-9"])]
        upisan = pg.spoji_popis(stari, novi, {"a", "d"})
        r = pg.uporedi_popise(upisan, novi)
        self.assertEqual([a["guid"] for a in r["izmenjeni"]], ["a"])
        self.assertEqual([a["guid"] for a in r["novi"]], ["d"])
        self.assertEqual(r["uklonjeni"], [])


ZAGLAVLJE = ("Закон о нечему\nНАПОМЕНА ИЗДАВАЧА: Усклађени износи објављени су у „Службеном гласнику РС”, бр. 3 од 22. јануара 2010,"
             " 115/2025 и {}примењују се од 1. јануара.\nЧлан 1.\nТекст.")


class UskladjeniIznosi(unittest.TestCase):
    def test_prepoznaje_propis(self):
        self.assertTrue(pg.iznosi_se_uskladjuju(ZAGLAVLJE.format("")))
        self.assertFalse(pg.iznosi_se_uskladjuju("Закон\nЧлан 1.\nИзноси се плаћају у динарима."))
        self.assertFalse(pg.iznosi_se_uskladjuju("Одлука\nНа основу члана 2. Одлуке о усклађеним износима, објављене у „Гласнику”"))

    def test_broj_uskladjivanja(self):
        stari = ZAGLAVLJE.format("")
        self.assertEqual(pg.broj_uskladjivanja(stari, ZAGLAVLJE.format("120/2026, 134/2026 ")), "134/2026")
        self.assertEqual(pg.broj_uskladjivanja(stari, ZAGLAVLJE.format("7 од 31. децембра 2026, ")), "7/2026")
        self.assertIsNone(pg.broj_uskladjivanja(stari, stari.replace("Текст", "Друго")))
        # isti broj u telu starog teksta (pozivanje na drugi propis) ne sme da sakrije usklađivanje
        telo = stari + "\nЧлан." * pg.ZAGLAVLJE + "\nУредба („Службени гласник РС”, број 134/2026)."
        self.assertEqual(pg.broj_uskladjivanja(telo, ZAGLAVLJE.format("134/2026 ")), "134/2026")

    def test_ista_verzija_dobija_istoriju(self):
        stari, novi = akt("92/2023", {"1": ["100 динара"], "2": ["исто"]}), akt("92/2023", {"1": ["105 динара"], "2": ["исто"]})
        ist = istorija.uskladi_iznose(None, stari, novi, "134/2026", "2026-01-01", "2027-01-01")
        self.assertEqual([(v["verzija"], v["vazi_od"], v["vazi_do"]) for v in ist["verzije"]],
                         [("92/2023, iznosi pre 134/2026", "2026-01-01", "2027-01-01"), ("92/2023", "2027-01-01", None)])
        self.assertEqual([(c["id"], c["verzija"], c["zamenila"]) for c in ist["clanovi"]],
                         [("z/cl-1", "92/2023, iznosi pre 134/2026", "92/2023")])
        self.assertEqual(istorija.proveri(ist, novi), [])
        # sledeće godine: ranija oznaka ostaje, a dosadašnji tekst dobija svoju
        treci = akt("92/2023", {"1": ["110 динара"], "2": ["исто"]})
        ist = istorija.uskladi_iznose(ist, novi, treci, "130/2027", "2026-01-01", "2028-01-01")
        self.assertEqual([(v["verzija"], v["vazi_od"]) for v in ist["verzije"]],
                         [("92/2023, iznosi pre 134/2026", "2026-01-01"), ("92/2023, iznosi pre 130/2027", "2027-01-01"), ("92/2023", "2028-01-01")])
        self.assertEqual([(c["verzija"], c["zamenila"]) for c in ist["clanovi"]],
                         [("92/2023, iznosi pre 134/2026", "92/2023, iznosi pre 130/2027"), ("92/2023, iznosi pre 130/2027", "92/2023")])
        self.assertEqual(istorija.proveri(ist, treci), [])

    def test_iznosi_u_istoj_verziji_teksta(self):
        tekst = ("Члан 1\n100 динара\n***Службени гласник РС, број 138/2022\n****Службени гласник РС, број 115/2025\n"
                 "Члан 2.\n100 динара\n*6Службени гласник РС, број 80/2026\nЧлан 3.\n100 динара")
        stari = akt("80/2026", {b: ["100 dinara"] for b in "123"})
        novi = akt("80/2026", {b: ["105 dinara"] for b in "123"})
        od = pg.raniji_iznosi_od(tekst, stari, ["z/cl-1", "z/cl-2", "z/cl-3"], ["2026-01-01", "2026-02-01", None, "2027-01-01"], "2027-01-01")
        self.assertEqual(od, {"z/cl-1": "2026-02-01"})  # član 2 je menjala poslednja izmena, za član 3 se ne zna
        ist = istorija.uskladi_iznose(None, stari, novi, "129/2026", None, "2027-01-01", od)
        self.assertEqual(istorija.proveri(ist, novi), [])
        ranije, _ = istorija.verzije_odredaba(ist, novi)
        self.assertEqual([(r["vazi_od"], r["vazi_do"], r["tacno"]) for b in "12" for r in ranije[f"z/cl-{b}/st-1"]],
                         [("2026-02-01", "2027-01-01", 0), (None, "2027-01-01", 0)])

    def test_nova_verzija_nije_uskladjivanje(self):
        with self.assertRaises(ValueError):
            istorija.uskladi_iznose(None, akt("1/2020", {"1": ["a"]}), akt("2/2021", {"1": ["b"]}), "2/2021", None, None)


class NovPodzakonskiAkt(unittest.TestCase):
    def test_ulazi_u_korpus_i_bez_osnova_u_zakonu(self):
        detalj = {"id": "pravilnik-o-necemu", "naziv_lat": "Pravilnik o nečemu", "vrsta": "Pravilnik", "eli": None,
                  "oblast_id": 1, "pokrivenost": "tekst", "veze": [], "glasnik": [{"broj": "130/2026", "uloga": "osnovni"}],
                  "izvori": {"pis": {"guid": "g1", "id": 1, "verzija_guid": "v1"}}}
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "pis" / "tekstovi").mkdir(parents=True)
            (t / "pis" / "tekstovi" / "g1.html").write_text("<p>Pravilnik</p>", encoding="utf-8")
            (t / "osnovi.json").write_text('{"akti": {}}', encoding="utf-8")
            (t / "uvoz.json").write_text("{}", encoding="utf-8")
            p = pg.Primena.__new__(pg.Primena)
            p.kes, p.podzakonski, p.akti, p.detalji = t, [], [], {"g1": detalj}
            p.cekaju, p.dogadjaji, p.promena_pis_id = {}, [], {}
            p.obradi = lambda r, d, zakon, dopuna: {"ishod": "nov", "id": r["id"], "dir": f"propisi/{r['id']}"}
            with mock.patch.multiple(pg.podz, REGISTAR=t / "registar.jsonl", OSNOVI=t / "osnovi.json",
                                     UVOZ=t / "uvoz.json", korpus=dict):
                p._podzakonski([detalj])
            uvoz = json.loads((t / "uvoz.json").read_text(encoding="utf-8"))
        self.assertEqual([d["ishod"] for d in p.dogadjaji], ["nov"])
        self.assertEqual(uvoz["pravilnik-o-necemu"]["ishod"], "uvezen")
        self.assertEqual(uvoz["pravilnik-o-necemu"]["osnov"], [])


class VremenskaLinija(unittest.TestCase):
    D = {"izvori": {"pis": {"id": 13}},
         "verzije": [{"pis_id": 10, "primena_od": "2024-01-01"}, {"pis_id": 11, "primena_od": "2026-08-01"},
                     {"pis_id": 12, "primena_od": "2026-12-10"}, {"pis_id": 13, "primena_od": "2026-12-26"}],
         "prethodne_verzije": [{"pis_id": "12", "naziv": "З: 1/2024-3, 71/2026-1, 125/2026-4"},
                               {"pis_id": "11", "naziv": "З: 1/2024-3, 71/2026-1"}, {"pis_id": "10", "naziv": "З: 1/2024-3"}]}

    def test_od_stare_do_nove_sa_medjuverzijom(self):
        self.assertEqual(pg.vremenska_linija(self.D, 11, "71/2026", "129/2026"), [
            {"verzija": "71/2026", "vazi_od": "2026-08-01"}, {"verzija": "125/2026", "vazi_od": "2026-12-10"},
            {"verzija": "129/2026", "vazi_od": "2026-12-26"}])

    def test_bez_istorije_u_pis_u(self):
        d = {**self.D, "verzije": [], "prethodne_verzije": []}
        self.assertEqual(pg.vremenska_linija(d, 11, "71/2026", "129/2026"),
                         [{"verzija": "71/2026", "vazi_od": None}, {"verzija": "129/2026", "vazi_od": None}])

    def test_datum_ne_ide_unazad(self):
        d = copy.deepcopy(self.D)
        d["verzije"][3]["primena_od"] = "2026-12-01"
        self.assertEqual(pg.vremenska_linija(d, 11, "71/2026", "129/2026")[-1]["vazi_od"], "2026-12-10")


class Istorija(unittest.TestCase):
    A = akt("71/2026", {"1": ["prvi"], "2": ["rok je 8 dana", "drugi stav"], "3": ["treći"]})
    B = akt("129/2026", {"1": ["prvi"], "2": ["rok je 15 dana", "drugi stav"], "4": ["četvrti"]})
    C = akt("130/2026", {"1": ["prvi "], "2": ["rok je 30 dana"], "4": ["četvrti"]})
    AB = [{"verzija": "71/2026", "vazi_od": "2026-08-01"}, {"verzija": "129/2026", "vazi_od": "2026-12-26"}]
    BC = [{"verzija": "129/2026", "vazi_od": "2026-12-26"}, {"verzija": "130/2026", "vazi_od": "2027-02-01"}]

    def test_cuva_samo_izmenjene_i_brisane(self):
        ist = istorija.dopuni(None, self.A, self.B, self.AB)
        self.assertEqual([(c["id"], c["promena"]) for c in ist["clanovi"]],
                         [("z/cl-2", "izmenjen"), ("z/cl-3", "brisan"), ("z/cl-4", "dodat")])
        self.assertEqual(ist["clanovi"][0]["clan"]["stavovi"][0]["tekst"], "rok je 8 dana")
        self.assertEqual(istorija.proveri(ist, self.B), [])

    def test_dve_izmene_zaredom(self):
        ist = istorija.dopuni(istorija.dopuni(None, self.A, self.B, self.AB), self.B, self.C, self.BC)
        self.assertEqual(istorija.proveri(ist, self.C), [])
        ranije, vazece = istorija.verzije_odredaba(ist, self.C)
        self.assertEqual([(v["verzija"], v["vazi_od"], v["vazi_do"], v["tacno"], v["tekst"]) for v in ranije["z/cl-2/st-1"]],
                         [("71/2026", "2026-08-01", "2026-12-26", 0, "rok je 8 dana"),
                          ("129/2026", "2026-12-26", "2027-02-01", 1, "rok je 15 dana")])
        self.assertEqual(vazece["z/cl-1"], {"vazi_od": "2026-08-01", "tacno": 0})  # nepromenjen kroz obe
        self.assertEqual(vazece["z/cl-2"], {"vazi_od": "2027-02-01", "tacno": 1})
        self.assertEqual(vazece["z/cl-4"], {"vazi_od": "2026-12-26", "tacno": 1})

    def test_medjuverzija_ciji_tekst_nemamo(self):
        linija = [self.AB[0], {"verzija": "125/2026", "vazi_od": "2026-12-10"}, self.AB[1]]
        ist = istorija.dopuni(None, self.A, self.B, linija)
        self.assertEqual(istorija.proveri(ist, self.B), [])
        self.assertIs(ist["verzije"][1]["preuzeta"], False)
        ranije, vazece = istorija.verzije_odredaba(ist, self.B)
        self.assertEqual(ranije["z/cl-2/st-1"][0]["vazi_do"], "2026-12-10")  # posle toga tekst nije poznat
        self.assertEqual(vazece["z/cl-2"], {"vazi_od": "2026-12-26", "tacno": 0})

    def test_obrisan_stav_i_clan_imaju_dan_od_kog_ih_nema(self):
        ist = istorija.dopuni(istorija.dopuni(None, self.A, self.B, self.AB), self.B, self.C, self.BC)
        ranije, _ = istorija.verzije_odredaba(ist, self.C)
        self.assertEqual([v["nema_od"] for v in ranije["z/cl-2/st-1"]], [None, None])
        self.assertEqual([v["nema_od"] for v in ranije["z/cl-2/st-2"]], [None, "2027-02-01"])  # obrisan tek u C
        self.assertEqual([v["nema_od"] for v in ranije["z/cl-3/st-1"]], ["2026-12-26"])
        linija = [self.AB[0], {"verzija": "125/2026", "vazi_od": "2026-12-10"}, self.AB[1]]
        ranije, _ = istorija.verzije_odredaba(istorija.dopuni(None, self.A, self.B, linija), self.B)
        brisan = ranije["z/cl-3/st-1"][0]
        self.assertEqual((brisan["vazi_do"], brisan["nema_od"]), ("2026-12-10", "2026-12-26"))

    def test_provera_hvata_neslaganje(self):
        ist = istorija.dopuni(None, self.A, self.B, self.AB)
        self.assertTrue(istorija.proveri(ist, self.C))
        ist["verzije"][0]["vazi_do"] = "2026-12-01"
        self.assertTrue(istorija.proveri(ist, self.B))
        with self.assertRaises(ValueError):
            istorija.dopuni(ist, self.C, self.B, self.BC)


if __name__ == "__main__":
    unittest.main()
