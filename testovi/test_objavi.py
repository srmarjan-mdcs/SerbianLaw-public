"""Izdanje korpusa (mcp/skripte/objavi.py, otisak.py) bez mreže i bez Cloudflare-a.

Pokretanje: python3 -m unittest discover -s testovi
"""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "mcp" / "skripte"))

import objavi  # noqa: E402
from otisak import otisak_stavova  # noqa: E402


class Otisak(unittest.TestCase):
    def test_zavisi_od_id_teksta_i_redosleda(self):
        a = [{"id": "z/cl-1/st-1", "tekst": "Prvi."}, {"id": "z/cl-1/st-2", "tekst": "Drugi."}]
        self.assertEqual(otisak_stavova(a), otisak_stavova([dict(x) for x in a]))
        self.assertNotEqual(otisak_stavova(a), otisak_stavova(a[::-1]))
        self.assertNotEqual(otisak_stavova(a), otisak_stavova([a[0], {**a[1], "tekst": "Drugi!"}]))


class Izgradnja(unittest.TestCase):
    def _pokreni(self, otisci, ulazi="u1"):
        d = Path(tempfile.mkdtemp())
        (d / "mcp" / "build").mkdir(parents=True)
        (d / "sajt" / "dist").mkdir(parents=True)
        for ime, o in zip(["mcp/build/statistika.json", "mcp/build/vektori_statistika.json", "sajt/dist/stanje.json"], otisci):
            (d / ime).write_text(json.dumps({"otisak_korpusa": o, "otisak_ulaza": ulazi}), encoding="utf-8")
        with mock.patch.object(objavi, "pokreni"), mock.patch.object(objavi, "BUILD", d / "mcp" / "build"), \
                mock.patch.object(objavi, "ROOT", d):
            return objavi.izgradi("python")

    def test_isti_otisci(self):
        self.assertEqual(self._pokreni(["abc", "abc", "abc"]), "abc")

    def test_razliciti_otisci_zaustavljaju_objavu(self):
        with self.assertRaises(objavi.Neuspeh):
            self._pokreni(["abc", "abd", "abc"])
        with self.assertRaises(objavi.Neuspeh):
            self._pokreni(["abc", "abc", None])

    def test_neusnimljene_izmene_ulaza_zaustavljaju_objavu(self):
        with self.assertRaises(objavi.Neuspeh):
            self._pokreni(["abc", "abc", "abc"], ulazi="u1+izmene")

    def test_grana_samo_na_suvo(self):
        self.assertEqual(objavi.main(["--dozvoli-granu"]), 2)

    def test_neocekivana_greska_posle_bookmarka_vraca_bazu(self):
        with mock.patch.object(objavi, "proveri_git", return_value="c0ffee"), \
                mock.patch.object(objavi, "izgradi", return_value="abc"), \
                mock.patch.object(objavi, "posalji_r2_indeks"), \
                mock.patch.object(objavi.pun_d1, "bookmark", return_value="bm1"), \
                mock.patch.object(objavi.pun_d1, "zapisi_povratak"), \
                mock.patch.object(objavi, "napuni_d1"), \
                mock.patch.object(objavi, "d1_otisci", side_effect=KeyError("results")), \
                mock.patch.object(objavi, "vrati") as vrati, \
                mock.patch.object(objavi.Path, "exists", return_value=True):
            self.assertEqual(objavi.main([]), 1)
        vrati.assert_called_once_with("bm1", None, False)

    def test_neuspeh_vraca_bazu_i_worker(self):
        with mock.patch.object(objavi, "proveri_git", return_value="c0ffee"), \
                mock.patch.object(objavi, "izgradi", return_value="abc"), \
                mock.patch.object(objavi, "posalji_r2_indeks"), \
                mock.patch.object(objavi.pun_d1, "bookmark", return_value="bm1"), \
                mock.patch.object(objavi.pun_d1, "zapisi_povratak"), \
                mock.patch.object(objavi.izmene, "pripremi", return_value=None), \
                mock.patch.object(objavi.izmene, "razlike", return_value=[]), \
                mock.patch.object(objavi.pun_d1, "main", side_effect=[0, 1]), \
                mock.patch.object(objavi, "vrati") as vrati, \
                mock.patch.object(objavi.Path, "exists", return_value=True):
            self.assertEqual(objavi.main([]), 1)
        vrati.assert_called_once_with("bm1", None, False)

    def test_neuspeh_slanja_u_r2_ne_dira_bazu(self):
        # R2 ide pre D1: ako slanje indeksa padne, D1 se ne puni i nema šta da se vraća
        with mock.patch.object(objavi, "proveri_git", return_value="c0ffee"), \
                mock.patch.object(objavi, "izgradi", return_value="abc"), \
                mock.patch.object(objavi, "posalji_r2_indeks", side_effect=objavi.Neuspeh("r2")), \
                mock.patch.object(objavi.pun_d1, "bookmark") as bookmark, \
                mock.patch.object(objavi.pun_d1, "main") as puni, \
                mock.patch.object(objavi, "vrati") as vrati, \
                mock.patch.object(objavi.Path, "exists", return_value=True):
            self.assertEqual(objavi.main([]), 1)
        bookmark.assert_not_called()
        puni.assert_not_called()
        vrati.assert_called_once_with(None, None, False)


class PunjenjeD1(unittest.TestCase):
    def _pokreni(self, puna=False, izmene_fajl=None, razlike=()):
        with mock.patch.object(objavi.izmene, "pripremi", return_value=izmene_fajl) as pripremi, \
                mock.patch.object(objavi.izmene, "razlike", return_value=list(razlike)), \
                mock.patch.object(objavi.pun_d1, "zapisi_povratak"), \
                mock.patch.object(objavi.pun_d1, "main", return_value=0) as puni:
            objavi.napuni_d1(objavi.izmene.KORPUS, "bm1", puna)
        return Path(puni.call_args.args[0][1]).name, pripremi.called

    def test_samo_izmene_kad_su_moguce(self):
        self.assertEqual(self._pokreni(izmene_fajl=Path("korpus-izmene.sql")), ("korpus-izmene.sql", True))

    def test_pun_upis_kad_razlika_nije_moguca_ili_na_zahtev(self):
        self.assertEqual(self._pokreni(), ("korpus.sql", True))
        self.assertEqual(self._pokreni(puna=True), ("korpus.sql", False))

    def test_razlika_posle_upisa_je_neuspeh(self):
        with self.assertRaisesRegex(objavi.Neuspeh, "--puna"):
            self._pokreni(izmene_fajl=Path("korpus-izmene.sql"), razlike=["odredbe: 1 redova u D1, očekivano 2"])


class CiscenjeR2(unittest.TestCase):
    def _pokreni(self, istorija, novi, zadrzi=3, neuspeli=()):
        pozivi = []

        def wrangler(args, **kw):
            pozivi.append(args)
            if args[:3] == ["r2", "object", "get"]:
                if istorija is None:
                    return mock.Mock(returncode=1, stdout="")
                return mock.Mock(returncode=0, stdout="upozorenje wranglera\n" + json.dumps({"kljucevi": istorija}))
            if args[:3] == ["r2", "object", "delete"]:
                return mock.Mock(returncode=1 if args[3].endswith(neuspeli) and neuspeli else 0, stdout="")
            return mock.Mock(returncode=0, stdout="")

        d = Path(tempfile.mkdtemp())
        with mock.patch.object(objavi.pun_d1, "wrangler", side_effect=wrangler), mock.patch.object(objavi, "BUILD", d):
            obrisani = objavi.ocisti_r2(novi, zadrzi)
        upisano = json.loads((d / "vektori_istorija.json").read_text(encoding="utf-8"))["kljucevi"]
        return obrisani, upisano, pozivi

    def test_prva_objava_bez_istorije(self):
        obrisani, upisano, _ = self._pokreni(None, "v/a.bin")
        self.assertEqual((obrisani, upisano), ([], ["v/a.bin"]))

    def test_cuva_poslednja_tri(self):
        obrisani, upisano, pozivi = self._pokreni(["v/1", "v/2", "v/3", "v/4"], "v/5")
        self.assertEqual(obrisani, ["v/1", "v/2"])
        self.assertEqual(upisano, ["v/3", "v/4", "v/5"])
        self.assertNotIn(["r2", "object", "delete", "serbianlaw-vektori/v/5", "--remote"], pozivi)

    def test_ponovljena_objava_istog_kljuca_ne_brise_ga(self):
        obrisani, upisano, _ = self._pokreni(["v/1", "v/2", "v/3"], "v/2")
        self.assertEqual((obrisani, upisano), ([], ["v/1", "v/3", "v/2"]))

    def test_neobrisan_ostaje_u_istoriji(self):
        obrisani, upisano, _ = self._pokreni(["v/1", "v/2", "v/3"], "v/4", neuspeli=("v/1",))
        self.assertEqual((obrisani, upisano), ([], ["v/1", "v/2", "v/3", "v/4"]))

    def test_zadrzi_najmanje_dva(self):
        self.assertEqual(objavi.main(["--zadrzi-r2", "1"]), 2)


if __name__ == "__main__":
    unittest.main()
