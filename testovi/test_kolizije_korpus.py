"""Kandidati kolizija za ceo korpus (alati/kandidati_korpus.py): signali, obuhvat i stabilne oznake."""
from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
import kandidati_korpus as kk  # noqa: E402


class TestKandidatiKorpus(unittest.TestCase):
    def test_kolicine_u_kontekstu(self):
        a = kk.kolicine("o zahtevu odlučuje u roku od 30 dana od dana prijema urednog zahteva.")
        b = kk.kolicine("o zahtevu odlučuje u roku od trideset dana od dana prijema urednog zahteva.")
        c = kk.kolicine("o zahtevu odlučuje u roku od 90 dana od dana prijema urednog zahteva.")
        self.assertEqual(a, b)  # broj rečima i ciframa je ista vrednost
        self.assertEqual(set(a), set(c))
        self.assertNotEqual(a, c)

    def test_trajanje_u_razlicitim_jedinicama(self):
        tri_meseca = kk.kolicine("odlučuje u roku od tri meseca od dana prijema urednog zahteva.")
        sezdeset = kk.kolicine("odlučuje u roku od 60 dana od dana prijema urednog zahteva.")
        devedeset = kk.kolicine("odlučuje u roku od 90 dana od dana prijema urednog zahteva.")
        self.assertEqual(set(tri_meseca), set(sezdeset))  # ista veličina: trajanje
        k = next(iter(tri_meseca))
        self.assertFalse(kk.iste_vrednosti(tri_meseca[k], sezdeset[k]))
        self.assertTrue(kk.iste_vrednosti(tri_meseca[k], devedeset[k]))  # 3 meseca ≈ 90 dana
        godina = kk.kolicine("u roku od jedne godine od dana objavljivanja podatka")
        meseci = kk.kolicine("u roku od 12 meseci od dana objavljivanja podatka")
        k = next(iter(godina))
        self.assertTrue(kk.iste_vrednosti(godina[k], meseci[k]))
        self.assertEqual(kk.trajanje_tekst(tri_meseca[next(iter(tri_meseca))].pop()), "3 mes.")
        self.assertEqual(kk.trajanje_tekst(60.0), "60 dana")
        self.assertFalse(kk.iste_vrednosti({50.0}, {51.0}, "%"))  # tolerancija važi samo za trajanje
        self.assertTrue(kk.iste_vrednosti({50.0}, {50.0}, "%"))

    def test_odbacivanje_razlicite_materije(self):
        self.assertEqual(kk.razlog_odbacivanja(
            "protiv rešenja iz stava 1. ovog člana može se izjaviti žalba u roku od osam dana",
            "na rešenje iz st. 2. i 3. ovog člana može se izjaviti žalba u roku od 15 dana"), "interno")
        self.assertEqual(kk.razlog_odbacivanja(
            "protiv rešenja turističkog inspektora može se izjaviti žalba ministru",
            "protiv rešenja vodnog inspektora može se izjaviti žalba ministru"), "inspekcija")
        self.assertEqual(kk.razlog_odbacivanja(
            "i najmanje pet godina radnog iskustva u struci", "i najmanje tri godine radnog iskustva u struci"),
            "iskustvo")
        self.assertIsNone(kk.razlog_odbacivanja(
            "o zahtevu narodna banka srbije odlučuje u roku od 90 dana",
            "o zahtevu narodna banka srbije odlučuje u roku od 60 dana"))

    def test_prilog_u_poslednjem_clanu(self):
        st = [{"tekst": t} for t in ("Ovaj zakon stupa na snagu osmog dana od dana objavljivanja.",
                                     "PROSTORNI PLAN REPUBLIKE SRBIJE OD 2010. DO 2020. GODINE", "Tekst plana.")]
        self.assertEqual(kk.pocetak_priloga(st), 1)
        self.assertEqual(kk.pocetak_priloga([{"tekst": "Ovaj zakon stupa na snagu."}, {"tekst": "Prilog 1"}]), 1)
        self.assertIsNone(kk.pocetak_priloga([{"tekst": "Prvi stav."}, {"tekst": "Drugi stav, običan tekst."}]))

    def test_kalendarska_godina_nije_trajanje(self):
        self.assertEqual(kk.kolicine("do 31. decembra 2025 godine primenjuje se"), {})

    def test_modalnost(self):
        self.assertEqual(kk.modalnost("protiv rešenja se ne može izjaviti žalba"), {"zabrana"})
        self.assertEqual(kk.modalnost("protiv rešenja se može izjaviti žalba"), {"dozvola"})
        self.assertEqual(kk.modalnost("maksimalni dozvoljeni iznos garancije"), set())

    def test_stabilna_oznaka(self):
        self.assertEqual(kk.oznaka_kandidata("a/cl-1/st-1", "b/cl-2/st-1"),
                         kk.oznaka_kandidata("b/cl-2/st-1", "a/cl-1/st-1"))
        self.assertRegex(kk.oznaka_kandidata("a", "b"), r"^H-[0-9a-f]{8}$")

    def test_obuhvat(self):
        def meta(naziv, vrsta="zakon", oblast=None):
            return {"naziv": naziv, "vrsta": vrsta, "oblast": oblast or []}
        self.assertIsNone(kk.razlog_izuzimanja(meta("Zakon o radu")))
        self.assertIsNone(kk.razlog_izuzimanja(meta("Zakon o preuzimanju akcionarskih društava")))
        self.assertEqual(kk.razlog_izuzimanja(meta("Zakon o potvrđivanju Sporazuma …")), "ratifikacija")
        self.assertEqual(kk.razlog_izuzimanja(meta("Zakon o budžetu Republike Srbije za 2020. godinu")), "budzet")
        self.assertEqual(kk.razlog_izuzimanja(meta("Zakon o zaduživanju Republike Srbije kod …")),
                         "pojedinacni-finansijski")

    def test_razlika_reci(self):
        a, b = kk.razlika_reci("Svaki punoletan, poslovno sposoban državljanin ima pravo da bira.",
                               "Svaki punoletan državljanin koji ima prebivalište ima pravo da bira.")
        self.assertIn("poslovno sposoban", a)
        self.assertIn("prebivalište", b)

    def test_registar_bez_praznih_opisa(self):
        import json
        for ime in ("kandidati.json", "kandidati-korpus.json"):
            for k in json.loads((ROOT / "kolizije" / ime).read_text(encoding="utf-8"))["kandidati"]:
                self.assertTrue(k["opis"].strip(), k["id"])
                self.assertNotIn("↔  ()", k["opis"], k["id"])


@unittest.skipUnless(importlib.util.find_spec("numpy"), "numpy je u alati/requirements-kolizije.txt; test se pokreće u poslu kolizije-korpus")
class TestIzborSuseda(unittest.TestCase):
    def test_izjednacenja_ne_zavise_od_redosleda(self):
        import numpy as np
        # Dug red sa izjednačenjima: np.argpartition (SIMD) tu bira proizvoljne indekse (npr. 742, 749, ...),
        # a izbor mora uvek biti najmanjih indeksa.
        n = 5000
        S = np.full((1, n), 0.8)
        S[0, 0] = 1.0  # sopstveni akt, isključen opsegom
        od, do = np.arange(n), np.arange(n) + 1
        parovi: dict = {}
        kk._top_parovi(S.copy(), 0, od, do, 0.55, 20, parovi)
        self.assertEqual(sorted(parovi), [(0, j) for j in range(1, 21)])
        self.assertEqual(parovi[(0, 1)], 0.8)

    def test_sum_u_poslednjim_bitovima_ne_menja_izbor(self):
        import numpy as np
        n = 3000
        S = np.full((1, n), 0.7)
        S[0, 0] = 1.0
        S[0, 2000:] += 1e-13  # razlika ispod zaokruživanja: i dalje izjednačenje
        od, do = np.arange(n), np.arange(n) + 1
        parovi: dict = {}
        kk._top_parovi(S.copy(), 0, od, do, 0.55, 5, parovi)
        self.assertEqual(sorted(parovi), [(0, j) for j in range(1, 6)])


if __name__ == "__main__":
    unittest.main()
