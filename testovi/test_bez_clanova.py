"""Akti bez članova: tačke, rimski odeljci i tekst bez numeracije (alati/bez_clanova.py)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "alati"), str(ROOT / "mcp" / "skripte")]
import bez_clanova  # noqa: E402
import ingest  # noqa: E402
import uvoz_zakona  # noqa: E402
from izgradi_indeks import izvuci_upucivanja, ref_u_id  # noqa: E402

ZAGLAVLJE = """На основу члана 43. Закона о Влади („Службени гласник РС”, број 55/05),
Влада доноси
ОДЛУКУ
о отварању канцеларије
„Службени гласник РС”, број 56 од 4. јуна 2021.
"""
POTPIS = """05 број 02-5035/2021
У Београду, 3. јуна 2021. године
Влада
Председник,
"""


def razlozi(telo: str, potpis: str = POTPIS) -> dict:
    doc = ingest.parse(ZAGLAVLJE + telo + potpis, podzakonski=True)
    ingest.assign_ids(doc, "akt")
    return doc


def id_jevi(doc: dict) -> list[str]:
    return [c["id"] for c in doc["clanovi"]]


class BezClanova(unittest.TestCase):
    def test_tacke_i_potpis(self):
        doc = razlozi("1. Отвара се Канцеларија:\n1) у Валети;\n2) у Риму.\nДруги став.\n2. Ова одлука ступа на снагу.\n")
        self.assertEqual(id_jevi(doc), ["akt/tac-1", "akt/tac-2"])
        prva = doc["clanovi"][0]
        self.assertEqual([s["id"] for s in prva["stavovi"]], ["akt/tac-1/st-1", "akt/tac-1/st-2"])
        self.assertEqual([t["id"] for t in prva["stavovi"][0]["tacke"]], ["akt/tac-1/st-1/t-1", "akt/tac-1/st-1/t-2"])
        self.assertEqual(prva["stavovi"][0]["tekst"], "Otvara se Kancelarija:")
        self.assertEqual(doc["sluzbeni_glasnik"], ["56/2021"])
        self.assertEqual(doc["prilozi"][0]["tekst"][0], "05 broj 02-5035/2021")
        md = ingest.to_markdown(doc)
        self.assertIn("###### Tačka 1\n", md)
        self.assertIn('<a id="tac-1-st2"></a>Drugi stav.', md)
        self.assertNotIn("Član", md)

    def test_rimske_odredbe(self):
        doc = razlozi("I\nОбразује се Одбор:\n1. за праћење;\n2. за надзор.\nII\nОво решење објавити.\n")
        self.assertEqual(id_jevi(doc), ["akt/odl-I", "akt/odl-II"])
        self.assertEqual(len(doc["clanovi"][0]["stavovi"][0]["tacke"]), 2)

    def test_rimski_naslovi_oko_tacaka(self):
        doc = razlozi("I. УВОДНЕ ОДРЕДБЕ\n1. Прва.\n2. Друга.\nII\nЗАВРШНЕ ОДРЕДБЕ\n3. Трећа.\n")
        self.assertEqual(id_jevi(doc), ["akt/tac-1", "akt/tac-2", "akt/tac-3"])
        self.assertEqual([c["glava"] for c in doc["clanovi"]],
                         ["I. UVODNE ODREDBE", "I. UVODNE ODREDBE", "II ZAVRŠNE ODREDBE"])

    def test_numeracija_ispocetka_u_odeljku(self):
        doc = razlozi("I. УВОДНЕ ОДРЕДБЕ\n1. Прва.\n2. Друга.\nII. ЗАВРШНЕ ОДРЕДБЕ\n1. Трећа.\n")
        self.assertEqual(id_jevi(doc), ["akt/tac-I-1", "akt/tac-I-2", "akt/tac-II-1"])
        self.assertEqual(bez_clanova.naziv_jedinice(doc["clanovi"][2]), "Odeljak II, tačka 1")

    def test_unutrasnji_spisak_ne_prekida_tacke(self):
        doc = razlozi("1. Прва.\n2. Прописи су:\n1. Закон о раду;\n2. Закон о младима;\n3. Закон о спорту.\n3. Трећа.\n")
        self.assertEqual(id_jevi(doc), ["akt/tac-1", "akt/tac-2", "akt/tac-3"])
        self.assertEqual(len(doc["clanovi"][1]["stavovi"][0]["tacke"]), 3)
        self.assertEqual(doc["clanovi"][2]["stavovi"][0]["tekst"], "Treća.")
        self.assertEqual(doc["nejasna_numeracija"], 1)

    def test_tekst_bez_numeracije_i_akt_bez_teksta(self):
        self.assertEqual(id_jevi(razlozi("да је Споразум ступио на снагу.\n")), ["akt/tekst"])
        with self.assertRaises(StopIteration):
            razlozi("", potpis="")

    def test_uzastopni_naslovi_odeljaka(self):
        doc = razlozi("I. ОПШТИ ДЕО\nII. МЕРЕ\n1. Прва.\n2. Друга.\nIII. ЗАВРШНИ ДЕО\n", potpis="")
        self.assertEqual(doc["clanovi"][0]["glava"], "I. OPŠTI DEO – II. MERE")
        self.assertEqual(doc["clanovi"][-1]["stavovi"][-1]["tekst"], "III. ZAVRŠNI DEO")

    def test_umetnuta_tacka_bez_tacke_iza_broja(self):
        doc = razlozi("1. Прва.\n2. Друга.\n2а Уметнута.\n3. Трећа.\n7а Није тачка.\n")
        self.assertEqual(id_jevi(doc), ["akt/tac-1", "akt/tac-2", "akt/tac-2a", "akt/tac-3"])

    def test_samo_pdf(self):
        for zaglavlje in ("", "„Службени лист СРЈ”, број 28 од 4. јуна 1993.\n"):
            with self.assertRaises(StopIteration):
                ingest.parse(zaglavlje + "НАПОМЕНА ИЗДАВАЧА:\nPDF-ови гласила у којима су објављени основни текст "
                             "прописа и текстови измена и допуна налазе се са десне стране\n", podzakonski=True)

        for red in ("Документ не може бити приказан.", "ADR 2021 Vol I", "Volume 1", "Погледати прилог RID_Tom_1"):
            with self.assertRaises(StopIteration):
                razlozi(red + "\n", potpis="")

    def test_naslov_u_redu_sa_brojem_clana(self):
        for a, b in (("Члан 1. Предмет", "Члан 2. Трајање"), ("ЧЛАН 1 – ПРЕДМЕТ", "ЧЛАН 2 – ТРАЈАЊЕ"),
                     ("Предмет\nЧЛАН 1.", "Трајање\nЧЛАН 2.")):
            doc = razlozi(f"{a}\nТекст.\n{b}\nДруги.\n")
            self.assertEqual(id_jevi(doc), ["akt/cl-1", "akt/cl-2"])
            self.assertEqual([(c["naslov"] or c["odeljak"]).lower() for c in doc["clanovi"]], ["predmet", "trajanje"])

    def test_clanovi_imaju_prednost(self):
        doc = razlozi("Члан 1.\nТекст.\n1. тачка\nЧлан 2.\nТекст.\n")
        self.assertEqual(id_jevi(doc), ["akt/cl-1", "akt/cl-2"])

    def test_problemi(self):
        doc = razlozi("1. Прва.\n2. Друга.\n4. Четврта.\n")
        self.assertEqual([p["kod"] for p in uvoz_zakona.problemi_jedinica(doc)], ["rupe_u_numeraciji"])

    def test_upucivanja(self):
        nadji = lambda i, t: [(u["cilj_akt"], u["cilj_clan"], u["cilj_stav"]) for u in izvuci_upucivanja(i, "akt", t, {})]  # noqa: E731
        self.assertEqual(nadji("akt/tac-3/st-1", "Kancelarija iz tačke 1. stav 2. ove odluke"), [("akt", "tac-1", 2)])
        self.assertEqual(nadji("akt/tac-3/st-2", "rok iz stava 1. ove tačke"), [("akt", "tac-3", 1)])
        # „član 5“ bez naziva akta ne može biti član akta koji nema članove
        self.assertEqual(nadji("akt/tac-3/st-1", "prava iz člana 5."), [])
        self.assertEqual(nadji("akt/cl-3/st-1", "prava iz člana 5."), [("akt", "5", None)])
        self.assertEqual(ref_u_id({"akt": "akt", "clan": "tac-3", "stav": 1}), "akt/tac-3/st-1")
        self.assertEqual(ref_u_id({"akt": "akt", "clan": "3", "stav": 1}), "akt/cl-3/st-1")


if __name__ == "__main__":
    unittest.main()
