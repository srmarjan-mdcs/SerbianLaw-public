"""Zlatni testovi za `alati/ingest.py` i `alati/izvori/pis_tekst.py`
(član/stav/tačka/podtačka, sidra, samostalni članovi, pismo, napomene PIS-a).

Pokretanje: python3 -m unittest discover -s testovi
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

KOREN = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOREN / "alati"))
sys.path.insert(0, str(KOREN / "alati" / "izvori"))

import bez_clanova  # noqa: E402
import ingest as ing  # noqa: E402
import pis_tekst  # noqa: E402
import uvoz_zakona  # noqa: E402

# Izmišljen propis u obliku koji daje pis_tekst.py (ćirilica, pasus po liniji).
ULAZ = """ЗАКОН
о примеру
"Службени гласник РС", бр. 1 од 3. јануара 2020, 2 од 5. фебруара 2021.
I. OСНОВНЕ ОДРЕДБЕ
Предмет
Члан 1.
Овај закон уређује пример.
Члан 2.
Орган је дужан да:
1) води евиденцију о:
(1) лицима,
(2) предметима;
2) објављује извештај.
Брисан је ранији став 2. (види члан 1. Закона - 2/2021-3)
Овај члан примењује се сходно.
Члан 22љ
Cудска заштита је обезбеђена.
ОДРЕДБЕ КОЈЕ НИСУ УНЕТЕ У "ПРЕЧИШЋЕН ТЕКСТ" ЗАКОНА
Закон о изменама Закона о примеру: „Службени гласник РС“, број 2/2021-3
Члан 3.
Овај закон ступа на снагу осмог дана од дана објављивања.
"""


class TestIngest(unittest.TestCase):
    def setUp(self) -> None:
        self.doc = ing.parse(ULAZ.replace("\n", "\r\n"))  # CRLF se normalizuje
        ing.assign_ids(self.doc, "primer")

    def test_osnovni_glasnik(self) -> None:
        self.assertEqual(self.doc["sluzbeni_glasnik"], ["1/2020", "2/2021"])

    def test_latinica_i_struktura(self) -> None:
        cl1 = self.doc["clanovi"][0]
        self.assertEqual(cl1["glava"], "I. OSNOVNE ODREDBE")  # latinično O u ćirilici
        self.assertEqual(cl1["naslov"], "Predmet")
        self.assertEqual(cl1["stavovi"][0]["tekst"], "Ovaj zakon uređuje primer.")

    def test_podtacke_pod_tackom(self) -> None:
        cl2 = self.doc["clanovi"][1]
        st1 = cl2["stavovi"][0]
        self.assertEqual(st1["id"], "primer/cl-2/st-1")
        self.assertEqual([t["id"] for t in st1["tacke"]], ["primer/cl-2/st-1/t-1", "primer/cl-2/st-1/t-2"])
        t1 = st1["tacke"][0]
        self.assertEqual(
            [(p["id"], p["tekst"]) for p in t1["podtacke"]],
            [("primer/cl-2/st-1/t-1/pt-1", "(1) licima,"), ("primer/cl-2/st-1/t-1/pt-2", "(2) predmetima;")],
        )
        self.assertNotIn("podtacke", st1["tacke"][1])
        # Redakcijska napomena nije stav; rečenica posle nabrajanja je stav 2.
        self.assertEqual(cl2["stavovi"][1]["tekst"], "Ovaj član primenjuje se shodno.")
        self.assertEqual(len(cl2["stavovi"]), 2)
        self.assertEqual(self.doc["napomene_redakcije"][0]["posle_clana"], "2")

    def test_slovna_oznaka_clana_i_mesovito_pismo(self) -> None:
        cl = self.doc["clanovi"][2]
        self.assertEqual(cl["broj"], "22lj")
        self.assertEqual(cl["stavovi"][0]["tekst"], "Sudska zaštita je obezbeđena.")

    def test_jedan_glasnik_broj(self) -> None:
        doc = ing.parse("ЗАКОН\n„Службени гласник РС“, број 14 од 7. фебруара 2022.\nЧлан 1.\nТекст.\n")
        self.assertEqual(doc["sluzbeni_glasnik"], ["14/2022"])
        self.assertEqual(ing.split_glasnik("14/2022 i 47/2026"), ["14/2022", "47/2026"])

    def test_samostalni_clanovi_ostali_oblici_zaglavlja(self) -> None:
        for naslov, broj in (
            ("Закон о изменама Закона о примеру: “Службени гласник РС”, број 61/2007-17", "61/2007"),
            ("Закон о изменама и допунама Закона о примеру: „Службени лист СФРЈ“, број 39/1985-1129", "39/1985"),
            ("Закона о изменама Закона о примеру: \"Службени гласник РС\", број 101/2007-5", "101/2007"),
            ("Закон о изменама Закона о примеру: „Службени гласник РС”, 62/2023-29", "62/2023"),
            ('ОДРЕДБЕ КОЈЕ НИСУ УНЕТЕ У "ПРЕЧИШЋЕН ТЕКСТ" ЗАКОНА Закон о изменама Закона о примеру: '
             '"Службени гласник РС", број 92/2023-266', "92/2023"),
        ):
            doc = ing.parse(f"ЗАКОН\nЧлан 1.\nТекст.\n{naslov}\nЧлан 1.\nОвај закон ступа на снагу.\n")
            sam = doc["clanovi"][1]
            self.assertEqual(sam["samostalni_clan"]["sluzbeni_glasnik"], [broj], naslov)
            self.assertEqual(sam["stavovi"][0]["tekst"], "Ovaj zakon stupa na snagu.")

    def test_ostala_glasila_u_zaglavlju(self) -> None:
        # zakoni o potvrđivanju ugovora, savezni zakoni, zaglavlje bez „br.“, dan bez tačke
        for zaglavlje, ocekivano in (
            ('"Службени гласник РС - Међународни уговори", број 10 од 17. маја 2021.', ["10/2021"]),
            ("„Службени лист СРЈ“, број 9 од 2. марта 2001.", ["9/2001"]),
            ("„Службени лист СРЈ”, број 73 од 29. децембра 2000, „Службени гласник РС”, број 72 од 18. јула 2003",
             ["73/2000", "72/2003"]),
            ("„Службени гласник РС“, 116 од 22. децембра 2008, 103 од 14 децембра 2015", ["116/2008", "103/2015"]),
        ):
            doc = ing.parse(f"ЗАКОН\n{zaglavlje}\nЧлан 1.\nТекст.\n")
            self.assertEqual(doc["sluzbeni_glasnik"], ocekivano, zaglavlje)

    def test_samostalni_clan_uredbe(self) -> None:
        doc = ing.parse("УРЕДБА\nЧлан 1.\nТекст.\n"
                        "Уредба о изменама Уредбе о примеру: „Службени гласник РС“, број 5/2023-1\n"
                        "Члан 2.\nОва уредба ступа на снагу.\n")
        self.assertEqual(doc["clanovi"][1]["samostalni_clan"]["sluzbeni_glasnik"], ["5/2023"])

    def test_podtacka_bez_tacke_je_stav(self) -> None:
        doc = ing.parse("ЗАКОН\nЧлан 1.\n(1) Ово није подтачка.\n")
        self.assertEqual(doc["clanovi"][0]["stavovi"][0]["tekst"], "(1) Ovo nije podtačka.")

    def test_sidra_jedinstvena_i_samostalni_clan(self) -> None:
        md = ing.to_markdown(self.doc)
        self.assertIn('<a id="cl2-st1"></a>', md)
        self.assertIn('<a id="izm-2-2021-cl3-st1"></a>', md)
        self.assertIn("  - (1) licima,", md)
        cl3 = self.doc["clanovi"][3]
        self.assertEqual(cl3["samostalni_clan"],
                         {"naslov": "Zakon o izmenama Zakona o primeru", "sluzbeni_glasnik": ["2/2021"]})
        self.assertEqual(cl3["id"], "primer/izm-2-2021/cl-3")

    def test_velika_slova_digrafi(self) -> None:
        self.assertEqual(ing.u_latinicu("РАСПИСИВАЊЕ ИЗБОРА"), "RASPISIVANJE IZBORA")
        self.assertEqual(ing.u_latinicu("Љубав и ЉУБАВ"), "Ljubav i LJUBAV")
        self.assertEqual(ing.u_latinicu("ХII. ГЛАВА"), "XII. GLAVA")


    def test_prazan_istoimeni_clan_je_napomena(self) -> None:
        # „Član 134a / Brisan je … (vidi …) / Član 134a / tekst“: ostaje važeći tekst
        doc = ing.parse("ZAKON\nČlan 1.\nPrvi.\nČlan 1a\nBrisan je član 1a (vidi član 2. Zakona - 5/2020-1)\n"
                        "Član 1a\nNovi tekst.\nČlan 2.\n(vidi Odluku US - 6/2021-1)\nČlan 2.\nDrugi.\n")
        self.assertEqual([c["broj"] for c in doc["clanovi"]], ["1", "1a", "2"])
        self.assertEqual(doc["clanovi"][1]["stavovi"][0]["tekst"], "Novi tekst.")
        self.assertEqual(doc["clanovi"][2]["stavovi"][0]["tekst"], "Drugi.")
        self.assertIn("(vidi Odluku US - 6/2021-1)", [n["tekst"] for n in doc["napomene_redakcije"]])
        # „Član 3a / tekst / Član 3a. / Prestao je da važi (vidi …)“: član je prestao, tekst ide u napomene
        doc = ing.parse("ZAKON\nČlan 3a\nStari tekst.\nČlan 3a.\nPrestao je da važi (vidi član 9. Zakona - 1/2018-1)\n")
        self.assertEqual([(c["broj"], c["stavovi"]) for c in doc["clanovi"]], [("3a", [])])
        self.assertIn("Stari tekst.", [n["tekst"] for n in doc["napomene_redakcije"]])

    def test_razliciti_istoimeni_clanovi_ostaju(self) -> None:
        doc = ing.parse("ZAKON\nČlan 6.\nJedan.\nČlan 6.\nDrugi.\n")
        self.assertEqual([c["broj"] for c in doc["clanovi"]], ["6", "6"])


class TestPisTekst(unittest.TestCase):
    def test_html_u_tekst(self) -> None:
        html = (
            '<p><span class="redakcijskipreciscentekst">Редакцијски пречишћен текст</span></p>'
            '<p class="bold">Састав суда.</p>'
            '<P class="clan">Члан 1.</P>'
            '<p class="Basic-Paragraph">Први&nbsp;став\n  текста.</p>'
            '<p><span class="hide-change">*Службени гласник РС, број 47/2026</span></p>'
            '<p class="Basic-Paragraph"><span class="hide-change">*Службени гласник РС, број</span> 47/2026</p>'
            '<p> </p>'
        )
        self.assertEqual(pis_tekst.html_u_tekst(html), "Састав суда\nЧлан 1.\nПрви став текста.\n")

    def test_inline_napomena_ne_brise_stav(self) -> None:
        html = ('<p class="Basic-Paragraph">Прави став закона.'
                '<span class="hide-change">*Службени гласник РС, број 47/2026</span></p>')
        self.assertEqual(pis_tekst.html_u_tekst(html), "Прави став закона.\n")

    def test_html_u_tekst_van_pasusa(self) -> None:
        """Tekst u <div>/<td> van <p> ne sme da ispadne, a redosled ostaje kao u dokumentu."""
        html = ('<html><head><title>Zakon</title><style>p {x: 1}</style></head><body><div class="story">'
                '<div>Редакцијски пречишћен текст</div><div class="clan">Члан 1.</div><div>Први <b>став</b>.</div>'
                '<p class="clan">Члан 2.</p><table><tr><td>А</td><td><p>Б</p></td></tr></table>Влада<br/>с.р.'
                '</div></body></html>')
        self.assertEqual(pis_tekst.html_u_tekst(html), "Члан 1.\nПрви став.\nЧлан 2.\nА\nБ\nВлада\nс.р.\n")



class ZaglavljaTest(unittest.TestCase):
    def test_zvezdica_i_spojeno(self):
        popravi_zaglavlja = ing.popravi_zaglavlja
        ulaz = ["Član 27.", "Prvi stav.", "Član 28.*", "Drugi stav.", "Član 29. Stavljanje u promet određenih opasnih hemikalija mogu da obavljaju samo pravna lica.",
                "Član 5. Zakona o radu primenjuje se.", "Član 31. Nije sledeći broj."]
        self.assertEqual(popravi_zaglavlja(ulaz), ["Član 27.", "Prvi stav.", "Član 28.", "Drugi stav.", "Član 29.",
                                          "Stavljanje u promet određenih opasnih hemikalija mogu da obavljaju samo pravna lica.", "Član 5. Zakona o radu primenjuje se.",
                                          "Član 31. Nije sledeći broj."])

    def test_ceo_akt_sa_spojenim_zaglavljima(self):
        recenica = "Ovim zakonom uređuje se integrisano upravljanje hemikalijama i druga pitanja."
        ulaz = [f"Član 1. {recenica}", f"Član 2. {recenica}", f"Član 4. {recenica}*"]
        self.assertEqual(ing.popravi_zaglavlja(ulaz), ["Član 1.", recenica, "Član 2.", recenica, "Član 4.", recenica + "*"])

    def test_zvezdica_posle_istog_broja_ostaje_tekst(self):
        ulaz = ["Član 8.", "Ukupni rashodi.", "Član 8*", "Član 9.", "Osnovica."]
        self.assertEqual(ing.popravi_zaglavlja(ulaz), ulaz)

    def test_ugovor_u_clanu_se_ne_deli(self):
        ulaz = ["Član 2.", "Tekst Sporazuma glasi:", "Član 1. Definicije", "Član 3. Obaveze strana", "Član 3.", "Kraj.",
                "Član 4. Definicije"]
        self.assertEqual(ing.popravi_zaglavlja(ulaz), ulaz)

class NapomeneTest(unittest.TestCase):
    def test_napomene_pis_nisu_stavovi(self):
        doc = ing.parse(
            "ЗАКОН\nЧлан 152.\nПрви став.\nДруги став.\n"
            "Чл. 153-177ђ\nПрестали су да важе (види члан 278. Закона - 95/2018-267)\n"
            "2.2.6. Сливна водна накнада\n"
            "Брисани су називи чланова 178. до 182. (види члан 2. Закона - 93/2012-27)\n"
            "Чл. 178. до 182.\nБрисани су (види члан 2. Закона - 93/2012-27)\n"
            "Концесиона накнада\nЧлан 183.\nТекст члана 183.\n")
        c152, c183 = doc["clanovi"]
        self.assertEqual([s["tekst"] for s in c152["stavovi"]], ["Prvi stav.", "Drugi stav."])
        self.assertEqual(c183["naslov"], "Koncesiona naknada")
        self.assertEqual(len(doc["napomene_redakcije"]), 6)  # 5 napomena + naslov brisanog dela 2.2.6.

    def test_clan_koji_je_prestao_da_vazi_nema_stav_ni_tudji_naslov(self):
        doc = ing.parse("ЗАКОН\nЧлан 19.\nТекст.\nНакнаде\nЧлан 20.\n"
                        "Престао је да важи (види члан 278. Закона - 95/2018-267).\n"
                        "Забрана дискриминације\nЧлан 21.\nНакнаде се не могу одређивати.\n")
        c20, c21 = doc["clanovi"][1:]
        self.assertEqual(c20["stavovi"], [])
        self.assertEqual(c21["naslov"], "Zabrana diskriminacije")

    def _stavovi(self, telo: str) -> list[dict]:
        doc = ing.parse(f"ZAKON\nČlan 1.\n{telo}\nČlan 2.\nKraj.\n")
        ing.assign_ids(doc, "a")
        self.doc = doc
        return doc["clanovi"][0]["stavovi"]

    def test_kazna_u_posebnom_pasusu_pripada_stavu(self):
        st = self._stavovi("(1) Ko izazove paniku,\nkazniće se zatvorom do tri godine.\n"
                           "(2) Ako je delo iz stava 1. učinjeno na skupu,\nučinilac će se kazniti zatvorom do pet godina.")
        self.assertEqual([s["id"] for s in st], ["a/cl-1/st-1", "a/cl-1/st-2"])
        self.assertEqual(st[0]["tekst"], "(1) Ko izazove paniku,\nkazniće se zatvorom do tri godine.")
        self.assertIn('<a id="cl1-st2"></a>(2) Ako', ing.to_markdown(self.doc))
        # i bez odštampanih brojeva, i kad kazna stoji iza tačaka
        self.assertEqual(len(self._stavovi("Ko prevari drugog,\nkazniće se zatvorom.")), 1)
        st = self._stavovi("Ko:\n1) laže;\n2) krade,\nkazniće se zatvorom.")
        self.assertEqual((len(st), len(st[0]["tacke"]), st[0]["nastavak"]), (1, 2, "kazniće se zatvorom."))
        self.assertEqual(ing.delovi_stava(st[0]), ["Ko:", "1) laže;", "2) krade,", "kazniće se zatvorom."])

    def test_brisani_stavovi_ne_pomeraju_odstampane_brojeve(self):
        st = self._stavovi("(1) Prvi.\nSt. (2)-(3) brisani su (vidi član 17. Zakona – 62/2023-56).\n(2) Drugi.\n(5) Peti.\n(5a) Posle petog.")
        self.assertEqual([s["id"].split("-")[-1] for s in st], ["1", "2", "5", "5a"])
        self.assertEqual([x["tekst"][:13] for x in self.doc["napomene_redakcije"]], ["St. (2)-(3) b"])

    def test_stav_iza_tacaka_nije_podtacka(self):
        st = self._stavovi("(1) Uslovi su:\n1) prvi:\n(1) a;\n(2) b;\n2) drugi.\n(2) Drugi stav:\n1) tačka:\n– alineja.\n(3) Treći.")
        self.assertEqual([s["tekst"][:3] for s in st], ["(1)", "(2)", "(3)"])
        self.assertEqual(len(st[0]["tacke"][0]["podtacke"]), 2)
        self.assertEqual(st[1]["tacke"][0]["tekst"], "1) tačka:\n– alineja.")

    def test_potpis_iza_numerisanih_stavova_ostaje_zaseban(self):
        st = self._stavovi("(1) Stupa na snagu:\n– odmah.\n(2) Drugi.\nSačinjeno u Beogradu.\nZa vladu.\n(1) This Agreement.")
        self.assertEqual([s["tekst"][:9] for s in st], ["(1) Stupa", "(2) Drugi", "Sačinjeno", "Za vladu.", "(1) This "])
        self.assertEqual([s["id"].split("-")[-1] for s in st], ["1", "2", "3", "4", "5"])

    def test_spisak_u_zagradama_iza_uvodnog_stava_nije_numeracija_stavova(self):
        st = self._stavovi("Uslovi su:\n(1) prvi;\n(2) drugi.")
        self.assertEqual([s["id"].split("-")[-1] for s in st], ["1", "2", "3"])

    def test_napomena_usred_clana_ne_pomera_stavove(self):
        for napomena in ("Брисан је ранији став 3. (Види члан 47. Закона - 40/2021-1)",
                         "Брисан је ранији став 2. (видичлан 30. Закона - 86/2019-31)",
                         "НАПОМЕНА ИЗДАВАЧА: Престао је да важи став 1. овог члана у делу …"):
            doc = ing.parse(f"ЗАКОН\nЧлан 1.\nПрви.\nДруги.\n{napomena}\nТрећи.\n")
            self.assertEqual([s["tekst"] for s in doc["clanovi"][0]["stavovi"]], ["Prvi.", "Drugi.", "Treći."], napomena)

    def test_napomena_spojena_sa_naslovom_i_nezatvorena_zagrada(self):
        doc = ing.parse("ЗАКОН\nЧлан 1.\nТекст.\nЧлан 2.\n"
                        "Брисан је (види члан 45. Закона - 24/2018-95)Право на помоћ\n"
                        "Члан 3.\nТекст.\nЧлан 4.\nПрестао је да важи (види члан 100. Закона - 101/2005-91\n"
                        "Члан 5.\nТекст.\n")
        cl = {c["broj"]: c for c in doc["clanovi"]}
        self.assertEqual(cl["2"]["stavovi"], [])
        self.assertEqual(cl["3"]["naslov"], "Pravo na pomoć")
        self.assertEqual(cl["4"]["stavovi"], [])

    def test_zvezdica_na_kraju_stava_nije_naslov(self):
        doc = ing.parse("ЗАКОН\nЧлан 1.\nПрви став.\nДруги став.*\nТрећи став.*\nНаслов\nЧлан 2.\nТекст.\n")
        self.assertEqual(len(doc["clanovi"][0]["stavovi"]), 3)
        self.assertEqual(doc["clanovi"][1]["naslov"], "Naslov")

    def test_opseg_clanova_bez_napomene_ostaje_tekst(self):
        doc = ing.parse("ЗАКОН\nЧлан 1.\nТекст.\nЧл. 5. и 6.\nНаставак.\n")
        self.assertIn("Čl. 5. i 6.", [s["tekst"] for s in doc["clanovi"][0]["stavovi"]])


    def test_fusnota_glasnika_ispred_clana_nije_naslov(self):
        doc = ing.parse("ZAKON\n„Službeni glasnik RS“, br. 1/2020\nČlan 1.\nPrvi stav.\n"
                           "**Službeni glasnik RS, broj 24/2021\nČlan 2.\nDrugi stav.\n")
        self.assertIsNone(doc["clanovi"][1].get("naslov"))
        self.assertEqual([s["tekst"] for s in doc["clanovi"][0]["stavovi"]], ["Prvi stav."])
        self.assertIn({"posle_clana": "1", "tekst": "**Službeni glasnik RS, broj 24/2021"},
                      doc["napomene_redakcije"])

    def test_fusnote_glasnika_na_kraju_clana_su_napomene(self):
        doc = ing.parse("ZAKON\n„Službeni glasnik RS“, br. 1/2020\nČlan 1.\nPrvi stav.*\nDrugi stav.**\n"
                        "**Službeni glasnik RS, broj 24/2021\n***Službeni glasnik RS, broj 5/2023\n"
                        "Član 2.\nTreći stav.\n")
        self.assertEqual([s["tekst"] for s in doc["clanovi"][0]["stavovi"]], ["Prvi stav.*", "Drugi stav.**"])
        self.assertEqual([n["tekst"] for n in doc["napomene_redakcije"] if n["posle_clana"] == "1"],
                         ["**Službeni glasnik RS, broj 24/2021", "***Službeni glasnik RS, broj 5/2023"])


class OstecenaZaglavlja(unittest.TestCase):
    def test_sledeci_clan_se_prepoznaje(self):
        for z in ("Члан 2 .", "Члан2.", "Члан. 2.", "Члана 2.", "Члаи 2", "Члан 2..", "Члан 2./p>", "Члан 2.1", "члан 2."):
            doc = ing.parse(f"ЗАКОН\nЧлан 1.\nПрви.\n{z}\nДруги.\nЧлан 3.\nТрећи.\n")
            self.assertEqual([c["broj"] for c in doc["clanovi"]], ["1", "2", "3"], z)
        doc = ing.parse("ЗАКОН\nЧлан 1.\nПрви.\nЧлан 1а .\nПрви а.\n")
        self.assertEqual([c["broj"] for c in doc["clanovi"]], ["1", "1a"])

    def test_van_redosleda_ostaje_tekst(self):
        doc = ing.parse("ЗАКОН\nЧлан 7.\nСедми.\nЧлан 3.1\nТекст.\n")
        self.assertEqual([c["broj"] for c in doc["clanovi"]], ["7"])


class SamostalniClanoviPodzakonskog(unittest.TestCase):
    def test_aneks_i_izmene(self):
        for red, glasnik in (
                ("Анекс Посебног колективног уговора за полицијске службенике: „Службени гласник РС”, број 62/2020-3", ["62/2020"]),
                ("Измене и допуне Статута Коморе: “Службени гласник РС”, број 98/2020-109", ["98/2020"]),
                ("Посебан колективни уговор о допуни уговора: „Службени гласник РС”, број 92/2020-5", ["92/2020"]),
                ('Правилник о изменама Правилника: "Службени гласник РС", бр. 77/2016-53 и 82/2016-34 (исправка)', ["77/2016", "82/2016"])):
            doc = ing.parse(f"УГОВОР\nЧлан 1.\nПрви.\nЧлан 2.\nДруги.\nОДРЕДБЕ КОЈЕ НИСУ УНЕТЕ У „ПРЕЧИШЋЕН ТЕКСТ“ УГОВОРА\n"
                            f"{red}\nЧлан 2.\nОвај анекс ступа на снагу.\n", podzakonski=True)
            self.assertEqual([c["broj"] for c in doc["clanovi"]], ["1", "2", "2"], red)
            self.assertEqual(doc["clanovi"][2]["samostalni_clan"]["sluzbeni_glasnik"], glasnik)
            self.assertNotIn("ponavljanje", doc["clanovi"][2])


class PonovljeniBrojevi(unittest.TestCase):
    """Aneks iza osnovnog teksta podzakonskog akta ponavlja brojeve članova."""
    TEKST = "УГОВОР\nЧлан 1.\nПрви.\nЧлан 2.\nДруги.\nЧлан 1.\nПрви анекса.\nЧлан 3.\nТрећи.\nЧлан 1.\nПрви другог анекса.\n"

    def test_podzakonski_dobija_poseban_id(self):
        doc = ing.parse(self.TEKST, podzakonski=True)
        md = ing.to_markdown(doc)
        ing.assign_ids(doc, "ugovor")
        self.assertEqual([c["id"] for c in doc["clanovi"]],
                         ["ugovor/cl-1", "ugovor/cl-2", "ugovor/cl-1-p2", "ugovor/cl-3", "ugovor/cl-1-p3"])
        self.assertEqual(doc["clanovi"][2]["stavovi"][0]["id"], "ugovor/cl-1-p2/st-1")
        self.assertIn('<a id="cl1-p2-st1"></a>', md)
        self.assertIn("Član 1 (2. pojavljivanje u tekstu)", md)
        self.assertEqual([bez_clanova.ponavljanje_iz_id(c["id"]) for c in doc["clanovi"]], [None, None, 2, None, 3])
        self.assertEqual([p["kod"] for p in uvoz_zakona.problemi(doc, "x" * 10000, [])],
                         ["ponovljena_numeracija", "glasnik_nije_u_zaglavlju"])

    def test_zakon_ostaje_bez_oznake(self):
        doc = ing.parse(self.TEKST)
        self.assertFalse(any("ponavljanje" in c for c in doc["clanovi"]))
        self.assertIn("ponovljeni_brojevi_clanova", [p["kod"] for p in uvoz_zakona.problemi(doc, "x" * 10000, [])])


if __name__ == "__main__":
    unittest.main()
