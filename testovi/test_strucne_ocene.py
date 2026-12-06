"""Stručne ocene: telo GitHub issue formulara → zapis u kolizije/ocene."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "alati"))
import strucne_ocene as so  # noqa: E402

TELO = """### Nalaz

k-0005

### Vaša ocena

kolizija (odredbe su u sukobu)

### Obrazloženje

Ustav traži da se izbori okončaju u roku od 60 dana.
Ponovno glasanje je deo izbora.

### Odredbe na koje se pozivate

ustav-rs/cl-114/st-2
zipr/cl-22/st-1
Zakon o Ustavnom sudu, član 50

### Ime i prezime

Petar Đurić

### Zvanje i uloga

advokat

### Stručni kredencijal

Advokatska komora Beograda, imenik advokata

### Javni link za proveru (nije obavezno)

_No response_

### Sukob interesa

nema

### Izjave

- [X] Ja sam autor ove ocene i podaci o meni su tačni.
- [X] Saglasan sam da se ocena objavi uz moje ime, zvanje i kredencijal, pod licencom CC BY 4.0. Saglasnost mogu da povučem i tada se ocena uklanja.
- [X] Razumem da ocena nije pravni savet i da ne menja status nalaza.
"""


def issue(telo: str = TELO) -> dict:
    return {"body": telo, "number": 7, "created_at": "2026-12-06T10:00:00Z", "html_url": "https://github.com/x/y/issues/7"}


class TestOcene(unittest.TestCase):
    def test_formular_u_zapis(self):
        o = so.ocena_iz_issue(issue())
        self.assertEqual(o["nalaz"], "K-0005")
        self.assertEqual(o["ocena"], "kolizija")
        self.assertEqual(o["odredbe"], ["ustav-rs/cl-114/st-2", "zipr/cl-22/st-1"])
        self.assertEqual(o["spoljne_odredbe"], ["Zakon o Ustavnom sudu, član 50"])
        self.assertIsNone(o["autor"]["provera_url"])
        self.assertIn("Ponovno glasanje", o["obrazlozenje"])
        self.assertEqual(so.slug(o["autor"]["ime"]), "petar-djuric")

    def test_nepostojeci_nalaz(self):
        with self.assertRaises(so.Greska):
            so.ocena_iz_issue(issue(TELO.replace("k-0005", "K-9999")))

    def test_heuristicki_kandidat_postoji(self):
        self.assertIn("H-0001", so.postojeci_nalazi())

    def test_izjave_obavezne(self):
        with self.assertRaises(so.Greska):
            so.ocena_iz_issue(issue(TELO.replace("- [X] Razumem", "- [ ] Razumem")))

    def test_link_mora_biti_https(self):
        with self.assertRaises(so.Greska):
            so.ocena_iz_issue(issue(TELO.replace("_No response_", "javascript:alert(1)")))

    def test_postojece_ocene_su_ispravne(self):
        self.assertEqual(so.proveri(), [])


if __name__ == "__main__":
    unittest.main()
