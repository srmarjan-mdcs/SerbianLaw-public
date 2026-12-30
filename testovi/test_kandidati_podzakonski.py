"""Kandidati podzakonski akt ↔ zakon (alati/kandidati_podzakonski.py): signali, obuhvat i ocenjenost."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
import kandidati_podzakonski as kp  # noqa: E402


class TestSignal(unittest.TestCase):
    ZAKON = "prigovor se podnosi u roku od 15 dana od dana prijema odluke."

    def test_razlicit_rok(self):
        sig, razlike = kp.signal(self.ZAKON, "prigovor se podnosi u roku od osam dana od dana prijema odluke.", 0.9, set())
        self.assertEqual(sig, "vrednost")
        self.assertEqual((razlike[0][1], razlike[0][2]), ({15.0}, {8.0}))

    def test_potvrdjena_velicina_se_ne_prijavljuje(self):
        """Kad se rok slaže sa sličnijim stavom, isti rok u manje sličnom stavu zakona nije signal."""
        potvrdjeno: set = set()
        pod = "žalba se podnosi u roku od 15 dana od dana prijema odluke."
        self.assertIsNone(kp.signal(self.ZAKON, pod, 0.9, potvrdjeno)[0])
        self.assertTrue(potvrdjeno)
        drugi = "tužba se podnosi u roku od 30 dana od dana prijema odluke."
        self.assertIsNone(kp.signal(drugi, pod, 0.5, potvrdjeno)[0])
        self.assertEqual(kp.signal(drugi, pod, 0.5, set())[0], "vrednost")

    def test_modalnost(self):
        a = "vozač može da preveze lice bez karte."
        self.assertEqual(kp.signal(a, "vozač ne sme da preveze lice bez karte.", 0.8, set())[0], "modalnost")
        self.assertIsNone(kp.signal(a, "vozač ne sme da preveze lice bez karte.", 0.5, set())[0])  # ispod praga
        # ista zabrana drugim rečima nije razlika
        self.assertIsNone(kp.signal("izdavač nije dužan da uplati sredstva.",
                                    "izdavač nema obavezu da uplati sredstva.", 0.8, set())[0])

    def test_nadleznost(self):
        zakon = "članove programskog saveta bira odbor narodne skupštine nadležan za informisanje."
        statut = "članove programskog saveta bira upravni odbor iz reda 30 kandidata."
        self.assertEqual(kp.razlika_nadleznosti(zakon, statut, set()), [("bira", ["odbor"], ["upravni odbor"])])
        # ministarstvo i ministar su isti organ, a povratni oblik („obrazuje se“) ne imenuje organ
        self.assertEqual(kp.razlika_nadleznosti("ministarstvo izdaje uverenje.", "uverenje izdaje ministar.", set()), [])
        self.assertEqual(kp.nadleznosti("sud časti obrazuje se u sedištu komore."), {})
        # radnja potvrđena u sličnijem stavu se ne prijavljuje
        potvrdjeno: set = set()
        kp.razlika_nadleznosti(statut, statut, potvrdjeno)
        self.assertEqual(kp.razlika_nadleznosti(zakon, statut, potvrdjeno), [])

    def test_primalac_podneska(self):
        self.assertEqual(kp.nadleznosti("žalba se podnosi upravnom odboru agencije."), {"→žalb": {"upravnom odboru"}})


class TestIzlaz(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.izlaz = json.loads((ROOT / "kolizije" / "kandidati-podzakonski.json").read_text(encoding="utf-8"))
        cls.ocene = {o["id"]: o for o in
                     json.loads((ROOT / "kolizije" / "ocene-llm.json").read_text(encoding="utf-8"))["ocene"]}

    def test_visi_akt_je_iz_osnova(self):
        meta = {p.parent.name: p for p in (ROOT / "propisi" / "podzakonski").glob("**/meta.json")}
        for k in self.izlaz["kandidati"]:
            visi, nizi = (k[s]["id"].split("/", 1)[0] for s in ("prva", "druga"))
            osnov = {o["akt"] for o in json.loads(meta[nizi].read_text(encoding="utf-8"))["osnov_donosenja"]}
            self.assertIn(visi, osnov, k["id"])

    def test_najvise_dva_para_po_stavu(self):
        broj: dict[str, int] = {}
        for k in self.izlaz["kandidati"]:
            if "nadleznost" in k["signali"]:
                continue  # taj signal ima sopstveno ograničenje, jedan par po stavu
            broj[k["druga"]["id"]] = broj.get(k["druga"]["id"], 0) + 1
        self.assertLessEqual(max(broj.values()), kp.MAKS_PAROVA)

    def test_kolizija_ima_pravilo(self):
        kolizije = [o for k in self.izlaz["kandidati"] if (o := self.ocene[k["id"]])["ocena"] == "kolizija"]
        self.assertTrue(kolizije)
        self.assertEqual({o["pravilo"] for o in kolizije}, {"lex superior"})


if __name__ == "__main__":
    unittest.main()
