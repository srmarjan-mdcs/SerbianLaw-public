"""Lokalna LLM ocena kolizija (alati/oceni_kandidate.py): upis, keš po hešu i CI provera da korak nije preskočen."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
import oceni_kandidate as ok  # noqa: E402

PAROVI = [
    {"id": "H-00000001", "a": {"id": "x/cl-1/st-1", "tekst_hash": "a1"}, "b": {"id": "y/cl-1/st-1", "tekst_hash": "b1"}},
    {"id": "H-00000002", "a": {"id": "x/cl-2/st-1", "tekst_hash": "a2"}, "b": {"id": "y/cl-2/st-1", "tekst_hash": "b2"}},
]


H1 = {"x/cl-1/st-1": "a1", "y/cl-1/st-1": "b1"}
H2 = {"x/cl-2/st-1": "a2", "y/cl-2/st-1": "b2"}


class TestOceniKandidate(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.ocene_put = mock.patch.object(ok, "OCENE", self.dir / "ocene-llm.json")
        self.ocene_put.start()
        self.stavovi = {"x/cl-1/st-1": "a1", "y/cl-1/st-1": "b1", "x/cl-2/st-1": "a2", "y/cl-2/st-1": "b2"}
        self.stanje = mock.patch.object(ok, "stanje_parova",
                                        side_effect=lambda: (json.loads(json.dumps(PAROVI)),
                                                             {i: {"tekst": t} for i, t in self.stavovi.items()},
                                                             {}, ok.ucitaj_ocene()))
        # heš teksta = sam tekst u testu
        mock.patch.object(ok, "norm_hash", side_effect=lambda t: t).start()
        self.stanje.start()

    def tearDown(self):
        mock.patch.stopall()

    def upisi(self, redovi: list[dict]) -> int:
        f = self.dir / "ocene.jsonl"
        f.write_text("\n".join(json.dumps(r) for r in redovi), encoding="utf-8")
        with redirect_stdout(StringIO()):
            return ok.main(["upisi", str(f)])

    def proveri(self, stari) -> tuple[int, str]:
        out = StringIO()
        with mock.patch.object(ok, "kandidati_na_grani", return_value=stari), redirect_stdout(out):
            rc = ok.main(["proveri", "--osnova", "origin/main"])
        return rc, out.getvalue()

    def test_upis_i_vazenje(self):
        rc = self.upisi([{"id": "H-00000001", "ocena": "nije-ista-materija", "pravilo": "nijedno",
                          "obrazlozenje": "Različiti postupci.", "formalizabilno": False}])
        self.assertEqual(rc, 0)
        o = ok.ucitaj_ocene()["H-00000001"]
        self.assertEqual(o["tekst_hash"], {"x/cl-1/st-1": "a1", "y/cl-1/st-1": "b1"})
        self.assertTrue(ok.vazi(PAROVI[0], ok.ucitaj_ocene()))
        izmenjen = {**PAROVI[0], "b": {"id": "y/cl-1/st-1", "tekst_hash": "b1-novo"}}
        self.assertFalse(ok.vazi(izmenjen, ok.ucitaj_ocene()))

    def test_neispravna_ocena(self):
        self.assertEqual(self.upisi([{"id": "H-00000001", "ocena": "mozda", "pravilo": "nijedno",
                                      "obrazlozenje": "x", "formalizabilno": False}]), 1)
        self.assertEqual(self.upisi([{"id": "H-99999999", "ocena": "kolizija", "pravilo": "nijedno",
                                      "obrazlozenje": "x", "formalizabilno": False}]), 1)

    def test_ci_pada_samo_za_nove_ili_izmenjene(self):
        # na osnovnoj grani isti parovi, isti tekst: zaostatak je samo upozorenje
        rc, out = self.proveri({"H-00000001": H1, "H-00000002": H2})
        self.assertEqual(rc, 0)
        self.assertIn("::warning", out)
        # drugi par je nov (nema ga na osnovnoj grani) i nije ocenjen: greška sa komandom
        rc, out = self.proveri({"H-00000001": H1})
        self.assertEqual(rc, 1)
        self.assertIn("H-00000002", out)
        self.assertIn("oceni_kandidate.py pripremi", out)
        # izmenjen tekst jedne strane: ocena više ne važi i CI pada
        self.upisi([{"id": i, "ocena": "nije-ista-materija", "pravilo": "nijedno", "obrazlozenje": "x",
                     "formalizabilno": False} for i in ("H-00000001", "H-00000002")])
        rc, _ = self.proveri({"H-00000001": H1, "H-00000002": H2})
        self.assertEqual(rc, 0)
        ocene = ok.ucitaj_ocene()
        ocene["H-00000002"]["tekst_hash"] = {"x/cl-2/st-1": "a2", "y/cl-2/st-1": "staro"}
        ok.sacuvaj(ocene)
        rc, _ = self.proveri({"H-00000001": H1, "H-00000002": {"x/cl-2/st-1": "a2", "y/cl-2/st-1": "staro"}})
        self.assertEqual(rc, 1)

    def test_zamenjene_strane_ne_ponistavaju_ocenu(self):
        self.upisi([{"id": "H-00000001", "ocena": "kolizija", "pravilo": "nijedno", "obrazlozenje": "x",
                     "formalizabilno": True}])
        zamenjen = {"id": "H-00000001", "a": PAROVI[0]["b"], "b": PAROVI[0]["a"]}
        self.assertTrue(ok.vazi(zamenjen, ok.ucitaj_ocene()))
        # ni CI ne vidi par kao izmenjen kada su strane na osnovnoj grani u drugom redosledu
        rc, _ = self.proveri({"H-00000001": {"y/cl-1/st-1": "b1", "x/cl-1/st-1": "a1"}, "H-00000002": H2})
        self.assertEqual(rc, 0)

    def test_ispao_par_ostaje_kao_kes(self):
        self.upisi([{"id": i, "ocena": "nije-ista-materija", "pravilo": "nijedno", "obrazlozenje": "x",
                     "formalizabilno": False} for i in ("H-00000001", "H-00000002")])
        # H-00000002 više nije kandidat, ali obe odredbe postoje sa istim tekstom: ocena ostaje
        sve = ok.ucitaj_ocene()
        stavovi = {i: {"tekst": t} for i, t in self.stavovi.items()}
        self.assertTrue(ok.ocena_jos_vazi(sve["H-00000002"], stavovi))
        # odredba izmenjena ili ukinuta: ocena se briše
        self.assertFalse(ok.ocena_jos_vazi(sve["H-00000002"], {**stavovi, "y/cl-2/st-1": {"tekst": "novo"}}))
        self.assertFalse(ok.ocena_jos_vazi(sve["H-00000002"], {"x/cl-2/st-1": {"tekst": "a2"}}))

    def test_sablonsko_obrazlozenje_se_odbija(self):
        self.assertEqual(ok.normalizuj_obrazlozenje('Rok 15 dana u „Zakonu A“ (čl. 3) i rok 8 dana.'),
                         ok.normalizuj_obrazlozenje('Rok 30 dana u „Zakonu B“ (čl. 7) i  rok 9 dana.'))
        sablon = [{"id": i, "ocena": "razlika-dopustena", "pravilo": "lex specialis", "formalizabilno": False,
                   "obrazlozenje": f"Dopuštena razlika: rok od {n} dana u „Zakonu {n}“."}
                  for i, n in (("H-00000001", 8), ("H-00000002", 15))]
        with mock.patch.object(ok, "MAKS_PONAVLJANJA", 1):
            self.assertEqual(self.upisi(sablon), 1)
            self.assertEqual(ok.ucitaj_ocene(), {})
            # pojedinačna obrazloženja prolaze
            sablon[1]["obrazlozenje"] = "Drugi postupak i drugi organ, nije ista materija."
            self.assertEqual(self.upisi(sablon), 0)
            self.assertEqual(len(ok.ucitaj_ocene()), 2)
            # ni nova ocena ne sme da ponovi tekst koji je već u bazi
            self.stavovi["x/cl-2/st-1"] = "a2"
            sablon[1]["obrazlozenje"] = "Dopuštena razlika: rok od 30 dana u „Zakonu C“."
            self.assertEqual(self.upisi(sablon[1:]), 1)


if __name__ == "__main__":
    unittest.main()
