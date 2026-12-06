"""Stručne ocene: telo GitHub issue formulara → zapis u kolizije/ocene."""
from __future__ import annotations

import json
import sys
import tempfile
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

    def test_heuristicki_kandidati_se_ne_ocenjuju(self):
        # H-oznake zavise od redosleda u kandidati.json i menjaju se sa korpusom
        self.assertNotIn("H-0001", so.postojeci_nalazi())
        with self.assertRaises(so.Greska):
            so.ocena_iz_issue(issue(TELO.replace("k-0005", "H-0001")))

    def test_cirilicno_ime_u_imenu_fajla(self):
        self.assertEqual(so.slug("Петар Ђурић"), "petar-djuric")
        self.assertEqual(so.slug("Љиљана Џаковић"), "ljiljana-dzakovic")

    def test_podnaslov_u_obrazlozenju_ostaje(self):
        telo = TELO.replace("Ponovno glasanje je deo izbora.", "### Zaključak\nPonovno glasanje je deo izbora.")
        o = so.ocena_iz_issue(issue(telo))
        self.assertIn("### Zaključak", o["obrazlozenje"])
        self.assertIn("Ponovno glasanje", o["obrazlozenje"])
        self.assertEqual(o["autor"]["ime"], "Petar Đurić")

    def test_samo_spoljne_odredbe(self):
        telo = TELO.replace("ustav-rs/cl-114/st-2\nzipr/cl-22/st-1\n", "")
        o = so.ocena_iz_issue(issue(telo))
        self.assertEqual(o["odredbe"], [])
        self.assertEqual(o["spoljne_odredbe"], ["Zakon o Ustavnom sudu, član 50"])
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self._proveri_zapis(d, o), [])

    def test_bez_odredbi(self):
        telo = TELO.replace("ustav-rs/cl-114/st-2\nzipr/cl-22/st-1\nZakon o Ustavnom sudu, član 50\n", "-\n")
        with self.assertRaises(so.Greska):
            so.ocena_iz_issue(issue(telo))

    def test_https_provera(self):
        for los in ["https://", "http://primer.rs", "javascript:alert(1)", "https://primer.rs/a b", "https:///x"]:
            self.assertFalse(so.ispravan_https(los), los)
        self.assertTrue(so.ispravan_https("https://pravni.fakultet.rs/nastavnici/1"))

    def test_proveri_odbija_opasan_link_iz_rucnog_pr_a(self):
        o = so.ocena_iz_issue(issue())
        o["autor"]["provera_url"] = "javascript:alert(1)"
        with tempfile.TemporaryDirectory() as d:
            greske = self._proveri_zapis(d, o)
        self.assertTrue(any("provera_url" in g for g in greske), greske)
        o["autor"]["provera_url"] = None
        o["izvor"] = "javascript:alert(1)"
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(any("izvor" in g for g in self._proveri_zapis(d, o)))

    def _proveri_zapis(self, d: str, o: dict) -> list[str]:
        f = Path(d) / o["nalaz"] / "test.json"
        f.parent.mkdir()
        f.write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
        return so.proveri(Path(d))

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
