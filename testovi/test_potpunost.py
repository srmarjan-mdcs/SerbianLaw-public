"""Potpunost teksta: PIS stranica → izvorni.txt → clanovi.json (alati/potpunost.py)."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "alati"), str(ROOT / "alati" / "izvori")]
import ingest  # noqa: E402
import pis_tekst  # noqa: E402
import potpunost  # noqa: E402

STRANICA = """<html><head><title>x</title><style>p{}</style></head><body>
<p><span class="redakcijskipreciscentekst">Редакцијски пречишћен текст</span></p>
<p class="odluka-zakon">ЗАКОН</p><p>о избеглицама</p><p>„Службени гласник РС”, број 18 од 4. априла 1992.</p>
<p class="clan">Члан 1.</p><p>Први став у висини од 100<span class="hide-change"><sup>1</sup></span> динара.</p>
<p><span class="hide-change">*Службени гласник РС, број 30/2010</span></p>
<div>Члан 2.</div><div>Овај закон ступа на снагу осмог дана.</div></body></html>"""


class Stranica(unittest.TestCase):
    def test_potpun_tekst(self):
        self.assertEqual(potpunost.uporedi(STRANICA, pis_tekst.html_u_tekst(STRANICA)), [])

    def test_nedostaje_kraj(self):
        # rupa na kraju akta: numeracija je uredna, pa je provera brojeva članova ne vidi
        skracen = pis_tekst.html_u_tekst(STRANICA).split("Члан 2.")[0]
        nalazi = potpunost.uporedi(STRANICA, skracen)
        self.assertEqual(len(nalazi), 1)
        self.assertIn("Члан2Овајзаконступанаснагу", nalazi[0])

    def test_nedostaje_red_u_sredini_i_visak(self):
        tekst = pis_tekst.html_u_tekst(STRANICA)
        self.assertIn("nedostaje", potpunost.uporedi(STRANICA, tekst.replace("о избеглицама\n", ""))[0])
        self.assertIn("nema na stranici", potpunost.uporedi(STRANICA, tekst + "Дописан ред.\n")[0])

    def test_napomene_pis_a_nisu_manjak(self):
        """Redakcijski dodaci, i sa greškom u kucanju, namerno izostaju iz izvorni.txt."""
        for napomena in ('<p class="redakcijskipreciscentekst">Редакцијски прећишћен текст</p>', "<p>Редакцисјки пречишћен текст</p>",
                         "<p>*Службени гласник РС, бро 135/2004</p>",
                         '<p>**Службени <span class="hide-change">гласник РС, број 13/2025</span></p>',
                         "<p>*Службени гласник РС - Међународни уговори, број 7/2024 (види Аутентично тумачење)</p>",
                         "<p>*Службени гласник РС, број 101/2003 - Одлука УСРС</p>",
                         '<p><span class="hide-change"><em>4.2. Промена намене шумског земљишта у грађевинско земљиште</em></span></p>',
                         '<p><span class="hide-change">Брисан је (види члан 13. Закона – 90/2007-3)</span></p>'):
            with self.subTest(napomena):
                self.assertEqual(potpunost.uporedi(napomena + STRANICA, pis_tekst.html_u_tekst(STRANICA)), [])
        self.assertTrue(potpunost.uporedi("<p>Службеник полаже испит до 2026</p>" + STRANICA, pis_tekst.html_u_tekst(STRANICA)))

    def test_greskom_sakrivena_odredba_ostaje(self):
        html = STRANICA + ('<p><span class="hide-change v2-clan-left-2">Опремом и објектима за вршење делатности сматрају се '
                           "добра одређена чланом 153. овог правилника.</span></p>")
        self.assertIn("Опремом и објектима", pis_tekst.html_u_tekst(html))
        self.assertEqual(potpunost.uporedi(html, pis_tekst.html_u_tekst(html)), [])
        self.assertEqual(len(potpunost.uporedi(html, pis_tekst.html_u_tekst(STRANICA))), 1)

    def test_pasus_bez_zatvaranja(self):
        # stariji akti: <p class="clan" /> bez </p>; ranije je više članova padalo u jedan red
        html = ('<p class="clan" /> Члан 3.<p /> Текст трећег члана.<p class="clan" /> Члан 4.<p /> Текст четвртог.'
                "</DIV><DIV><p>Члан 5.</DIV><DIV>Текст петог.</DIV>")
        tekst = pis_tekst.html_u_tekst(html)
        self.assertEqual(tekst.splitlines(), ["Члан 3.", "Текст трећег члана.", "Члан 4.", "Текст четвртог.",
                                              "Члан 5.", "Текст петог."])
        self.assertEqual(potpunost.uporedi(html, tekst), [])


class Struktura(unittest.TestCase):
    def razlozi(self, tekst: str) -> dict:
        doc = ingest.parse(tekst)
        ingest.assign_ids(doc, "akt")
        self.assertEqual(dict(potpunost.izgubljene_reci(tekst, doc)), {})
        return doc

    def test_tabela_na_kraju_clana_nije_naslov(self):
        redovi = "\n".join(f"Насеље {i}" for i in range(1, 9))
        doc = self.razlozi(f"ЗАКОН\nЧлан 1.\nОпштине су:\n{redovi}\nЗавршна одредба\nЧлан 2.\nСтупа на снагу.\n")
        self.assertEqual(doc["clanovi"][0]["stavovi"][7]["tekst"], "Naselje 7")
        self.assertEqual(doc["clanovi"][1]["naslov"], "Završna odredba")

    def test_spisak_iza_poslednjeg_clana_ide_u_prilog(self):
        doc = self.razlozi("ЗАКОН\nЧлан 1.\nСтупа на снагу.\nСПИСАК БОЛЕСТИ\n1) Беснило\n2) Сап\n")
        self.assertEqual(doc["prilozi"], [{"posle_clana": "1", "tekst": ["SPISAK BOLESTI", "1) Besnilo", "2) Sap"]}])

    def test_ispisane_oznake_glave(self):
        doc = self.razlozi("ЗАКОН\nЧлан 1.\nПрви.\nГлава друга\nНАСЛЕЂИВАЊЕ\nI. ЗАКОНСКИ НАСЛЕДНИЦИ\nКруг наследника\n"
                           "Члан 2.\nДруги.\nII. НУЖНИ НАСЛЕДНИЦИ\nНужни део\nЧлан 3.\nТрећи.\n")
        c2, c3 = doc["clanovi"][1:]
        self.assertEqual((c2["glava"], c2["odeljak"], c2["naslov"]),
                         ("Glava druga: NASLEĐIVANJE", "I. ZAKONSKI NASLEDNICI", "Krug naslednika"))
        self.assertEqual((c3["glava"], c3["odeljak"]), ("Glava druga: NASLEĐIVANJE", "II. NUŽNI NASLEDNICI"))

    def test_izgubljen_red_se_vidi(self):
        doc = ingest.parse("ЗАКОН\nЧлан 1.\nПрви став.\nДруги став.\n")
        doc["clanovi"][0]["stavovi"].pop()
        self.assertEqual(sum(potpunost.izgubljene_reci("ЗАКОН\nЧлан 1.\nПрви став.\nДруги став.\n", doc).values()), 2)


if __name__ == "__main__":
    unittest.main()
