"""Odgovori na stvarne životne situacije (mcp/test/slucajevi.json): svaki citat mora doslovno da stoji u važećem tekstu.

Kad praćenje Glasnika izmeni citiranu odredbu, test pada i kaže koji odgovor treba ponovo napisati."""
import json
import unittest
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLUCAJEVI = json.loads((ROOT / "mcp" / "test" / "slucajevi.json").read_text(encoding="utf-8"))["slucajevi"]


@cache
def stavovi(akt: str) -> dict[str, str]:
    putanje = list((ROOT / "propisi").glob(f"**/{akt}/clanovi.json"))
    assert len(putanje) == 1, f"{akt}: {len(putanje)} akata"
    doc = json.loads(putanje[0].read_text(encoding="utf-8"))
    return {s["id"]: "\n".join([s["tekst"], *(t["tekst"] for t in s["tacke"])]) for c in doc["clanovi"] for s in c["stavovi"]}


class Slucajevi(unittest.TestCase):
    def test_citati_su_doslovni(self):
        for s in SLUCAJEVI:
            for c in s["citati"]:
                with self.subTest(slucaj=s["id"], odredba=c["id"]):
                    self.assertIn(c["citat"], stavovi(c["id"].split("/")[0]).get(c["id"], ""))

    def test_odgovor_citira_sve_sto_je_potrebno(self):
        for s in SLUCAJEVI:
            citirano = {c["id"] for c in s["citati"]}
            for t in s["potrebno"]:
                with self.subTest(slucaj=s["id"], tacka=t["sta"]):
                    self.assertTrue(citirano & set(t["odredbe"]))


if __name__ == "__main__":
    unittest.main()
