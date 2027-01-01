"""Oznake PIS-a o izmenama članova (alati/izmene_clanova.py) i datum od kog važi današnji tekst člana."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "alati"), str(ROOT / "mcp" / "skripte")]

import izmene_clanova  # noqa: E402
from izgradi_indeks import vazece_po_oznakama  # noqa: E402

STRANA = """
<p class="clan">Члан 1.</p><p>Први став.</p>
<p class="clan">Члан 2.*</p><p>Став <span class="v2-clan-left-1">измењен</span>.</p><p class="v2-clan-left-2">Нов став.</p>
<p class="hide-change">*Службени гласник РС, број 75/2014</p><p class="hide-change">**Службени гласник РС, број 113/2017</p>
<p class="v2-italik-1">Измењен наслов</p><p class="hide-change">*Службени гласник РС, број 75/2014</p>
<p class="clan">Члан 3.</p><p>Став.</p>
<p class="clan">Члан 4.</p><p>Став.</p><p>Брисан је ранији став 2. (види члан 4. Закона - 113/2017-3)</p>
<p class="clan">Члан 5.</p><p>Став <span class="v2-clan-left-1">без напомене</span>.</p>
<p>ОДРЕДБЕ КОЈЕ НИСУ УНЕТЕ У "ПРЕЧИШЋЕН ТЕКСТ" ЗАКОНА</p>
<p class="clan">Члан 1.</p><p>Самостални.</p><p class="hide-change">*Службени гласник РС, број 13/2017</p>
"""
GLASNICI = ["24/2005", "75/2014", "13/2017", "113/2017"]
META = {"sluzbeni_glasnik": [{"broj": b} for b in GLASNICI], "verzija": {"zakljucno_sa": "113/2017"}}
CLANOVI = {"clanovi": [{"id": f"z/cl-{n}", "broj": str(n), "stavovi": []} for n in range(1, 6)]}


class TestOznake(unittest.TestCase):
    def test_napomene_po_clanovima(self):
        z = izmene_clanova.zapis(STRANA, META, CLANOVI)
        self.assertEqual(z["clanovi"], {"2": ["75/2014", "113/2017"], "3": ["75/2014"], "4": ["113/2017"]})
        self.assertEqual(z["nejasni"], ["5"])           # izmenjen deo bez napomene
        self.assertEqual(z["bez_oznake"], ["13/2017"])  # napomena posle „Odredbe koje nisu unete“ se ne računa

    def test_moguce_izmene(self):
        z = izmene_clanova.zapis(STRANA, META, CLANOVI)
        self.assertEqual(izmene_clanova.moguce_izmene(z, "1", GLASNICI), ["24/2005", "13/2017"])
        self.assertEqual(izmene_clanova.moguce_izmene(z, "3", GLASNICI), ["24/2005", "75/2014", "13/2017"])
        self.assertEqual(izmene_clanova.moguce_izmene(z, "5", GLASNICI), GLASNICI)

    def test_strana_koja_ne_odgovara_korpusu_se_preskace(self):
        self.assertIsInstance(izmene_clanova.zapis(STRANA, META, {"clanovi": [{"id": "z/cl-9", "broj": "9"}]}), str)

    def test_datum_po_clanu(self):
        z = izmene_clanova.zapis(STRANA, META, CLANOVI)
        def od(datumi):
            gl = [{"akt_id": "z", "broj": b, "stupanje_na_snagu": d} for b, d in zip(GLASNICI, datumi)]
            r = vazece_po_oznakama("z", "113/2017", CLANOVI, gl, {"z": z})
            return {i.split("-")[1]: x["vazi_od"] for i, x in r.items()}
        self.assertEqual(od(["2005-03-23", "2014-07-29", "2017-03-04", "2017-12-25"]),
                         {"1": "2017-03-04", "2": "2017-12-25", "3": "2017-03-04", "4": "2017-12-25", "5": "2017-12-25"})
        # nepoznat datum izmene: prvi kasniji poznat; bez ijednog kasnijeg člana nema u rezultatu
        self.assertEqual(od(["2005-03-23", "2014-07-29", None, "2017-12-25"])["1"], "2017-12-25")
        self.assertEqual(od(["2005-03-23", "2014-07-29", "2017-03-04", None]), {"1": "2017-03-04", "3": "2017-03-04"})
        # registar za drugu verziju teksta se ne koristi
        self.assertEqual(vazece_po_oznakama("z", "1/2020", CLANOVI, [], {"z": z}), {})

    def test_izmena_koje_nema_medju_izmenama_akta(self):
        """Usklađeni iznosi: broj 118/2025 je u napomeni, a nije među izmenama akta."""
        z = izmene_clanova.zapis(STRANA.replace("Члан 1.</p><p>Први став.</p>",
                                                "Члан 1.</p><p>Први став.</p><p>*Службени гласник РС, број 118/2025</p>"), META, CLANOVI)
        self.assertEqual((z["kasnije"], z["nejasni"]), ({"1": "118/2025"}, ["1", "5"]))
        gl = [{"akt_id": "z", "broj": b, "stupanje_na_snagu": "2017-12-25"} for b in GLASNICI]
        r = vazece_po_oznakama("z", "113/2017", CLANOVI, gl, {"z": z}, {"118/2025": "2025-12-26"})
        self.assertEqual((r["z/cl-1"]["vazi_od"], r["z/cl-2"]["vazi_od"]), ("2026-01-03", "2017-12-25"))
        # broj čiji datum objave ne znamo: član se izostavlja
        self.assertNotIn("z/cl-1", vazece_po_oznakama("z", "113/2017", CLANOVI, gl, {"z": z}, {}))

    def test_broj_glasnika_u_sledecem_redu(self):
        """Napomena prelomljena u dva reda je potpuna, ali ne uklanja drugi razlog zašto je član nejasan."""
        napomena = ('<p class="hide-change">*Службени гласник РС, број</p><p class="hide-change">75/2014</p>')
        o = izmene_clanova.oznake('<p class="clan">Члан 1.</p><p>Став.</p>' + napomena
                                  + '<p class="v2-italik-1">Наслов</p><p class="clan">Члан 2.</p><p>Став.</p>' + napomena)
        self.assertEqual(o["clanovi"], {"1": ["75/2014"], "2": ["75/2014"]})
        self.assertEqual(o["nejasni"], ["2"])

    def test_amandmani_na_ustav(self):
        """Amandmani I–XXIX menjaju 29 članova; ostali imaju isti tekst od 2006. godine."""
        z = izmene_clanova.ucitaj()["ustav-rs"]
        self.assertEqual(len(z["clanovi"]), 29)
        glasnici = ["98/2006", "115/2021", "16/2022"]
        self.assertEqual(izmene_clanova.moguce_izmene(z, "52", glasnici), ["98/2006"])
        self.assertEqual(izmene_clanova.moguce_izmene(z, "142", glasnici), ["98/2006", "16/2022"])

    def test_registar_odgovara_korpusu(self):
        self.assertEqual(izmene_clanova.proveri(), [])


if __name__ == "__main__":
    unittest.main()
