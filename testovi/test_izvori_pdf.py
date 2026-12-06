"""Testovi bez mreže i bez Tesseract-a za `alati/izvori/pdf_tekst.py` i `pdf_akt.py`.

Pokretanje: python3 -m unittest discover -s testovi
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "alati" / "izvori"))

import pdf_akt  # noqa: E402
import pdf_tekst  # noqa: E402  (pymupdf se uvozi tek u obradi)


class StariFontovi(unittest.TestCase):
    def test_sluzbeni_list(self):
        self.assertEqual(pdf_tekst.popravi_font("Jovana Ristiña, Æiro - raåun", "ABCDEF+SLTimesCir-Regular"),
                         "Jovana Ristića, Žiro - račun")
        self.assertEqual(pdf_tekst.popravi_font("o b j a v ÿ u j e", "SLHelveticaCir-Regular"), "o b j a v lj u j e")

    def test_yu_cirilica_u_ascii(self):
        self.assertEqual(pdf_tekst.popravi_font("o potvr|ivawu Konvencije o visokotehnolo{kom", "CirDutchBeli"),
                         "o potvrđivanju Konvencije o visokotehnološkom")
        self.assertEqual(pdf_tekst.popravi_font("ME\\UNARODNI UGOVORI", "MyriadCirBlack-BlackItal"),
                         "MEĐUNARODNI UGOVORI")

    def test_yu_latinica_samo_uz_slova(self):
        self.assertEqual(pdf_tekst.popravi_font("preduze}e „@eleznice [1] law", "LDutchBeli"),
                         "preduzeće „Železnice [1] law")
        self.assertEqual(pdf_tekst.popravi_font("^LAN 1. @ELEZNICE", "LDutchCrni"), "ČLAN 1. ŽELEZNICE")

    def test_ostali_fontovi_netaknuti(self):
        self.assertEqual(pdf_tekst.popravi_font("e-mail: a@b.rs {x}", "MyriadPro-Regular"), "e-mail: a@b.rs {x}")


BROJ = """\
S A D R Ž A J
Zakon o potvrđivanju Konvencije o zaštiti ptica – – – – – – – – – – – 3
Zakon o potvrđivanju Sporazuma o saradnji u oblasti kulture – – – – – 9

Na osnovu člana 112. stav 1. tačka 2. Ustava Republike Srbije, donosim

U K A Z

O PROGLAŠENJU ZAKONA O POTVRĐIVANJU KONVENCIJE O ZAŠTITI PTICA

Proglašava se Zakon o potvrđivanju Konvencije o zaštiti ptica.

Z A K O N

O POTVRĐIVANJU KONVENCIJE O ZAŠTITI PTICA

Član 1.
Potvrđuje se Konvencija o zaštiti ptica, sači-
njena u Bernu.

Član 2.
Ovaj zakon stupa na snagu osmog dana.

Na osnovu člana 112. stav 1. tačka 2. Ustava Republike Srbije, donosim

U K A Z

O PROGLAŠENJU ZAKONA O POTVRĐIVANJU SPORAZUMA O SARADNJI U OBLASTI KULTURE

Z A K O N

O POTVRDJIVANJU SP0RAZUMA O SARADNJl U 0BLASTI KULTURE

Clan ]
Potvrđuje se Sporazum.
"""


class PraćenjePreuzimanja(unittest.TestCase):
    def test_nenumericki_pdf_ne_rusi(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as d:
            kes = Path(d)
            (kes / "pis" / "pdf").mkdir(parents=True)
            (kes / "pis" / "pdf" / "12.pdf").write_bytes(b"x")
            (kes / "pis" / "pdf" / "privremeni.pdf").write_bytes(b"x")
            with mock.patch.object(pdf_tekst.pis, "ucitaj_popis", return_value=[]), \
                 mock.patch.object(pdf_tekst.pis, "pdf_akti", return_value=[{"reg_id": 12}]):
                self.assertFalse(pdf_tekst.preuzimanje_pdf_traje(kes))


class IzdvajanjeAkta(unittest.TestCase):
    def test_prvi_akt_bez_sadrzaja_i_do_sledeceg(self):
        deo, sigurnost = pdf_akt.izdvoji(BROJ, "Zakon o potvrđivanju Konvencije o zaštiti ptica (sa tekstom Konvencije)")
        self.assertGreater(sigurnost, 0.9)
        self.assertTrue(deo.startswith("Na osnovu"))
        self.assertIn("osmog dana", deo)
        self.assertNotIn("SARADNJI", deo)
        self.assertNotIn("– – –", deo)

    def test_naslov_sa_greskama_ocr(self):
        deo, sigurnost = pdf_akt.izdvoji(BROJ, "Zakon o potvrđivanju Sporazuma o saradnji u oblasti kulture")
        self.assertGreaterEqual(sigurnost, 0.6)
        self.assertIn("Potvrđuje se Sporazum.", deo)
        self.assertNotIn("ptica", deo)

    def test_akt_bez_prepoznatog_clana_ne_guta_sledeci(self):
        # prvi akt ima samo OCR varijante („Clan ]“, „Clan 2“), sledeći ima pravi „Član 1.“
        broj = (BROJ.replace("Član 1.\nPotvrđuje se Konvencija", "Clan ]\nPotvrđuje se Konvencija")
                .replace("Član 2.", "Clan 2")
                .replace("Clan ]\nPotvrđuje se Sporazum", "Član 1.\nPotvrđuje se Sporazum"))
        deo, _ = pdf_akt.izdvoji(broj, "Zakon o potvrđivanju Konvencije o zaštiti ptica")
        self.assertIn("osmog dana", deo)
        self.assertNotIn("SARADNJI", deo)

    def test_prazan_i_kratak_naziv(self):
        self.assertIsNone(pdf_akt.izdvoji(BROJ, ""))
        self.assertIsNone(pdf_akt.izdvoji(BROJ, "(prilog)"))

    def test_naslov_na_pocetku_teksta(self):
        # OCR ispustio prva slova naslova: kanta ne sme biti negativna
        mesta = pdf_akt.nadji_naslov("onopotvrdjivanjukonvencijeozastitiptica" + "x" * 50,
                                     pdf_akt.kljuc_naslova("Zakon o potvrdjivanju Konvencije o zaštiti ptica"))
        self.assertTrue(mesta)
        self.assertTrue(all(p >= 0 for p, _ in mesta))

    def test_nema_akta(self):
        self.assertIsNone(pdf_akt.izdvoji(BROJ, "Zakon o rudarstvu i geološkim istraživanjima"))

    def test_spajanje_pasusa(self):
        deo, _ = pdf_akt.izdvoji(BROJ, "Zakon o potvrđivanju Konvencije o zaštiti ptica")
        redovi = pdf_akt.spoji_pasuse(deo).splitlines()
        self.assertIn("Potvrđuje se Konvencija o zaštiti ptica, sačinjena u Bernu.", redovi)
        self.assertIn("Član 1.", redovi)
        self.assertIn("Član 2.", redovi)

    def test_clan_posle_ocr(self):
        deo, _ = pdf_akt.izdvoji(BROJ, "Zakon o potvrđivanju Sporazuma o saradnji u oblasti kulture")
        self.assertIn("Član 1.", pdf_akt.spoji_pasuse(deo).splitlines())

    def test_zaglavlja_strana(self):
        r = {"strane": [{"tekst": "Broj 5 – Strana 12\nSlužbeni glasnik RS – Međunarodni ugovori\n"
                                  "19. mart 2009. 14\nČlan 3.\nU „Službenom glasniku RS“, broj 5/2005, objavljeno je"}]}
        t = pdf_akt.tekst_broja(r)
        self.assertNotIn("Strana 12", t)
        self.assertNotIn("mart 2009", t)
        self.assertIn("Član 3.", t)
        self.assertIn("broj 5/2005, objavljeno", t)


if __name__ == "__main__":
    unittest.main()
