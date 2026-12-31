"""Statički sajt (sajt/izgradi.py): sve odredbe imaju sidra, stanje baze je na
svakoj strani, RSS je ispravan XML, a interni linkovi vode na postojeće strane."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST = ROOT / "sajt" / "dist"


class TestSajt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable, str(ROOT / "sajt" / "izgradi.py")], check=True, stdout=subprocess.DEVNULL)
        cls.strane = {p: p.read_text(encoding="utf-8") for p in DIST.rglob("*.html")}

    def test_svaka_odredba_ima_sidro(self):
        for meta in sorted((ROOT / "propisi").glob("**/meta.json")):
            akt = json.loads(meta.read_text(encoding="utf-8"))["id"]
            clanovi = json.loads((meta.parent / "clanovi.json").read_text(encoding="utf-8"))
            html = (DIST / "propisi" / akt / "index.html").read_text(encoding="utf-8")
            ids = set(re.findall(r'\bid="([^"]+)"', html))
            for c in clanovi["clanovi"]:
                for o in [c] + c["stavovi"]:
                    sidro = o["id"].split("/", 1)[1].replace("/", "-")
                    self.assertIn(sidro, ids, f"{o['id']} nema sidro na stranici akta")

    def test_fajlovi_staju_na_pages(self):
        """Cloudflare Pages ne prima fajl veći od 25 MiB (izgradi.py tada pada)."""
        for p in DIST.rglob("*"):
            if p.is_file():
                self.assertLessEqual(p.stat().st_size, 25 * 2**20, p.relative_to(DIST))

    def test_citat_stava(self):
        """app.js sklapa citat iz #tekst-akta (naziv, glasnik) i data-c stava; isti oblik kao oznaka u API-ju."""
        html = (DIST / "propisi" / "zakon-o-radu" / "index.html").read_text(encoding="utf-8")
        akt = re.search(r'id="tekst-akta" data-akt="([^"]+)" data-naziv="([^"]+)" data-glasnik="([^"]+)"', html)
        self.assertIsNotNone(akt)
        self.assertEqual(akt.group(1), "zakon-o-radu")
        self.assertEqual(akt.group(2), "Zakon o radu")
        self.assertTrue(akt.group(3).startswith("„Sl. glasnik RS“, br. 24/2005"), akt.group(3))
        stav = re.search(r'<div class="stav" id="cl-189-st-1" data-id="([^"]+)" data-c="([^"]+)">', html)
        self.assertIsNotNone(stav)
        self.assertEqual(stav.group(1), "cl-189/st-1")
        self.assertEqual(stav.group(2), "član 189. stav 1.")
        self.assertNotIn("data-citat=", html)

    def test_datum_po_clanu(self):
        """Strana Ustava zna da član 52 ima isti tekst od 2006, a član 142 ne (amandmani iz 2022)."""
        html = (DIST / "propisi" / "ustav-rs" / "index.html").read_text(encoding="utf-8")
        podaci = json.loads(re.search(r'id="podaci-akta"[^>]*>(.*?)</script>', html, re.S).group(1))
        self.assertIn("cl-52", podaci["clanovi_od"]["2006-11-08"])
        self.assertFalse([d for d, l in podaci["clanovi_od"].items() if "cl-142" in l])

    def test_jedinstveni_id_na_strani(self):
        for p, html in self.strane.items():
            ids = re.findall(r'\bid="([^"]+)"', html)
            dupli = {i for i, n in Counter(ids).items() if n > 1}
            self.assertFalse(dupli, f"{p}: dupli id {sorted(dupli)[:5]}")

    def test_stanje_baze_na_svakoj_strani(self):
        stanje = json.loads((DIST / "stanje.json").read_text(encoding="utf-8"))
        self.assertTrue(stanje["azurirano"] and stanje["najnoviji_glasnik"])
        for p, html in self.strane.items():
            self.assertIn("Baza ažurirana:", html, p)
            self.assertIn(f"„Sl. glasnik RS“ {stanje['najnoviji_glasnik']}", html, p)

    def test_pregledani_glasnik(self):
        """Pregledani broj iz registar/pracenje je na svakoj strani i nije stariji od najnovijeg u korpusu."""
        def kljuc(b):
            return tuple(int(x) for x in reversed(b.split("/")))
        izvestaji = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "registar" / "pracenje").glob("*.json")]
        ocekivan = max((i["do_broja"] for i in izvestaji), key=kljuc)
        stanje = json.loads((DIST / "stanje.json").read_text(encoding="utf-8"))
        self.assertEqual(stanje["pracenje_glasnika"], ocekivan)
        self.assertGreaterEqual(kljuc(ocekivan), kljuc(stanje["najnoviji_glasnik"]))
        for p, html in self.strane.items():
            self.assertIn(f"Službeni glasnik pregledan zaključno sa br. {ocekivan}", html, p)

    def test_datum_ocene_bez_duple_tacke(self):
        html = self.strane[DIST / "nalazi" / "index.html"]
        self.assertRegex(html, r"Poslednja LLM ocena: \d+\. \d+\. \d{4}\. ")

    def test_rss(self):
        kanal = ET.parse(DIST / "novo" / "rss.xml").getroot().find("channel")
        self.assertIsNotNone(kanal)
        self.assertTrue(kanal.findall("item"), "RSS nema stavki")

    def test_o_sajtu_i_uputstvo_za_mcp(self):
        o = (DIST / "o-projektu" / "index.html").read_text(encoding="utf-8")
        for sidro in ("sta-je", "prednosti", "kako", "stanje"):
            self.assertIn(f'id="{sidro}"', o)
        self.assertIn('href="/mcp/"', o)
        self.assertIn('href="/stanje/"', o)
        self.assertNotIn("<table", o)  # spisak akata je na /stanje/, ne na „O sajtu“
        stanje = (DIST / "stanje" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="filter-akata"', stanje)
        self.assertIn('id="tabela-stanja"', stanje)
        mcp = (DIST / "mcp" / "index.html").read_text(encoding="utf-8")
        for deo in ("claude mcp add", "mcpServers", "Add custom connector", "pretrazi", "procitaj_odredbu"):
            self.assertIn(deo, mcp)
        self.assertIn('href="/provera-predloga/"', o)
        predlog = (DIST / "provera-predloga" / "index.html").read_text(encoding="utf-8")
        for deo in ("sablon-predlog", "lake build", "#print axioms", "/mcp/", "K-0005"):
            self.assertIn(deo, predlog)

    def test_mnozina_akata(self):
        sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sajt"))
        from izgradi import rec_akt
        for n, ocekivano in [(1, "akt"), (2, "akta"), (4, "akta"), (5, "akata"), (11, "akata"), (12, "akata"),
                             (21, "akt"), (32, "akta"), (111, "akata"), (114, "akata"), (1865, "akata"), (1862, "akta")]:
            self.assertEqual(rec_akt(n), ocekivano, n)

    def test_interni_linkovi(self):
        provereni: set[str] = set()  # isti linkovi su na hiljadama strana: svaki se proverava jednom
        for p, html in self.strane.items():
            for href in set(re.findall(r'href="(/[^"#?]*)', html)) - provereni:
                provereni.add(href)
                if href.startswith("/api/"):
                    continue
                cilj = DIST / href.lstrip("/")
                if href.endswith("/") or cilj.is_dir():
                    cilj = cilj / "index.html"
                self.assertTrue(cilj.exists(), f"{p}: link {href} ne postoji")

    def test_linkovi_na_odredbe_iz_nalaza(self):
        # glavna strana nalaza i sve strane po oblastima
        strane = sorted((DIST / "nalazi").glob("**/index.html"))
        self.assertGreater(len(strane), 1, "nema strana nalaza po oblastima")
        sidra: dict[str, set[str]] = {}
        for p in strane:
            nalazi = p.read_text(encoding="utf-8")
            for akt, sidro in sorted(set(re.findall(r'href="/propisi/([^/]+)/#([^"]+)"', nalazi))):
                if akt not in sidra:
                    sidra[akt] = set(re.findall(r'\bid="([^"]+)"', self.strane[DIST / "propisi" / akt / "index.html"]))
                self.assertIn(sidro, sidra[akt], f"{p.relative_to(DIST)}: nepostojeće sidro {akt}#{sidro}")

    def test_strana_nalaza_prikazuje_stanje_llm_ocene(self):
        nalazi = (DIST / "nalazi" / "index.html").read_text(encoding="utf-8")
        self.assertTrue("LLM ocena zaostaje" in nalazi or "Ocenjeni su svi kandidati" in nalazi)

    def test_bez_inline_stilova_zbog_csp(self):
        # _headers ima style-src 'self' bez 'unsafe-inline'
        for p, html in self.strane.items():
            self.assertNotIn(' style="', html, p)
        js = (DIST / "assets" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("style=", js)
        self.assertNotIn(".style.", js)

    def test_mali_indeks_nalaza(self):
        ind = json.loads((DIST / "nalazi-indeks.json").read_text(encoding="utf-8"))
        self.assertIn("zinp/cl-60/st-2", ind["nalazi"])
        self.assertLess((DIST / "nalazi-indeks.json").stat().st_size, 200_000)

    def test_pis_i_eli_u_rezervnoj_pretrazi(self):
        if not (DIST / "pretraga.json").exists():
            # izgradi.py namerno izostavlja rezervnu pretragu kad bi bila veća od PRETRAGA_JSON_MAX
            self.skipTest("korpus je prevelik za rezervnu pretragu u pregledaču")
        p = json.loads((DIST / "pretraga.json").read_text(encoding="utf-8"))
        for akt in p["akti"].values():
            self.assertTrue(akt["pis_url"].startswith("https://"))
            self.assertIn("eli", akt)
        self.assertTrue(p["stavovi"])

    def test_prilozi_su_na_stranici(self):
        """Tekst iza poslednjeg člana (spisak zaraznih bolesti u Zakonu o veterinarstvu) mora da se vidi."""
        html = (DIST / "propisi" / "zakon-o-veterinarstvu" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="prilozi"', html)
        self.assertIn("Leptospiroza", html)


if __name__ == "__main__":
    unittest.main()
