"""Testovi bez mreže za `alati/izvori/mreza.py` i `alati/izvori/pis.py`.

Pokretanje: python3 -m unittest discover -s testovi
"""
from __future__ import annotations

import io
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "alati" / "izvori"))

import mreza  # noqa: E402
import pis  # noqa: E402

UZORAK = """
<table id="searchResultDTODetailsTable0"><tbody>
<tr><td colspan="2" class="sadrzajNadNaslov sadrzajNadNaslov1  "></td></tr>
<tr><td class="sadrzajHier sadrzajHier1">1</td>
<td class="sadrzajDiv sadrzajDiv1  ">
 <a class="sadrzajLink " href="https://pravno-informacioni-sistem.rs/viewAct/7057be7a-b010-42ab-a3cd-71771a33f2ae">Закон</a>
 <label class="sadrzajMiddle sadrzajMiddle1 ">о избору председника Републике</label>
 <label class="sadrzajRight sadrzajRight1 ">: 14/2022-3, 47/2026-3</label>
</td></tr><tr><td colspan="2" class="sadrzajPodNaslov sadrzajPodNaslov1 "></td></tr></tbody></table>
<table id="searchResultDTODetailsTable1"><tbody>
<tr><td colspan="2" class="sadrzajNadNaslov sadrzajNadNaslov2  ">АКТИ РЕПУБЛИЧКЕ ИЗБОРНЕ КОМИСИЈЕ:</td></tr>
<tr><td class="sadrzajHier sadrzajHier2">1.1</td>
<td class="sadrzajDiv sadrzajDiv2  ">
 <a class="sadrzajLink " href="https://pravno-informacioni-sistem.rs/viewAct/d7f9c42f-868d-43c0-be5c-e018493ad50f">Упутство</a>
 <label class="sadrzajMiddle sadrzajMiddle2 ">о спровођењу избора</label>
 <label class="sadrzajRight sadrzajRight2 ">: 20/2022-5</label>
</td></tr></tbody></table>
<table id="searchResultDTODetailsTable2"><tbody>
<tr><td colspan="2" class="sadrzajNadNaslov sadrzajNadNaslov2  "></td></tr>
<tr><td class="sadrzajHier sadrzajHier2">1.2</td>
<td class="sadrzajDiv sadrzajDiv2  ">
 <a class="sadrzajLink " href="https://pravno-informacioni-sistem.rs/viewAct/11111111-868d-43c0-be5c-e018493ad50f">Одлука</a>
 <label class="sadrzajMiddle sadrzajMiddle2 ">о броју листића</label>
</td></tr></tbody></table>
<table id="searchResultDTODetailsTable3"><tbody>
<tr><td colspan="2" class="sadrzajNadNaslov sadrzajNadNaslov1  "></td></tr>
<tr><td class="sadrzajHier sadrzajHier1">2</td>
<td class="sadrzajDiv sadrzajDiv1  ">
 <a class="sadrzajLink " href="https://pravno-informacioni-sistem.rs/viewAct/22222222-868d-43c0-be5c-e018493ad50f">Закон</a>
 <label class="sadrzajMiddle sadrzajMiddle1 ">о локалним изборима</label>
 <label class="sadrzajRight sadrzajRight1 ">: 14/2022-21</label>
</td></tr></tbody></table>
<table id="searchResultDTODetailsTable4"><tbody>
<tr><td colspan="2" class="sadrzajNadNaslov sadrzajNadNaslov2  "></td></tr>
<tr><td class="sadrzajHier sadrzajHier2">2.1</td>
<td class="sadrzajDiv sadrzajDiv2  ">
 <a class="sadrzajLink " href="https://pravno-informacioni-sistem.rs/viewAct/33333333-868d-43c0-be5c-e018493ad50f">Правилник</a>
 <label class="sadrzajMiddle sadrzajMiddle2 ">о обрасцима</label>
</td></tr></tbody></table>
"""


class ParsiranjeOblasti(unittest.TestCase):
    def setUp(self):
        self.akti = pis.parsiraj_oblast(UZORAK)

    def test_redovi(self):
        self.assertEqual([a["hijerarhija"] for a in self.akti], ["1", "1.1", "1.2", "2", "2.1"])
        z = self.akti[0]
        self.assertEqual(z["guid"], "7057be7a-b010-42ab-a3cd-71771a33f2ae")
        self.assertEqual(z["naziv"], "Закон о избору председника Републике")
        self.assertEqual(z["glasnik"], ["14/2022-3", "47/2026-3"])
        self.assertEqual(self.akti[2]["glasnik"], [])

    def test_grupa_vazi_za_bracu_i_ne_curi(self):
        g = [a["grupa"] for a in self.akti]
        self.assertEqual(g[1], "АКТИ РЕПУБЛИЧКЕ ИЗБОРНЕ КОМИСИЈЕ")
        self.assertEqual(g[2], "АКТИ РЕПУБЛИЧКЕ ИЗБОРНЕ КОМИСИЈЕ")  # brat bez sopstvenog nadnaslova
        self.assertIsNone(g[0])
        self.assertIsNone(g[3])  # novi matični zakon
        self.assertIsNone(g[4])  # njegov podzakonski akt


class IzborISlug(unittest.TestCase):
    def test_izbor_cuva_sve_oblasti(self):
        a = pis.parsiraj_oblast(UZORAK)
        redovi = []
        for oblast in (215, 999):
            for r in a:
                redovi.append({**r, "oblast_id": oblast, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ", str(oblast)]})
        izbor = pis.izaberi(redovi, ["zakon"])
        self.assertEqual(len(izbor), 2)
        self.assertEqual([o["id"] for o in izbor[0]["oblasti"]], [215, 999])

    def test_izbor_sve_vrste_zakoni_prvi(self):
        redovi = [{**r, "oblast_id": 215, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ"]}
                  for r in pis.parsiraj_oblast(UZORAK)]
        izbor = pis.izaberi(redovi, ["sve"])
        self.assertEqual(len(izbor), 5)
        self.assertEqual([r["vrsta"] for r in izbor[:2]], ["Закон", "Закон"])

    def test_vrsta_akta_sa_pridevom_i_mesovitim_pismom(self):
        for pis_vrsta, kljuc in [("Закон", "zakon"), ("Царински закон", "zakon"), ("Породични закон", "zakon"),
                                 ("Зaкoн", "zakon"), ("Законик", "zakonik"), ("Кривични законик", "zakonik"),
                                 ("Уставни закон", "ustavni_zakon"), ("Устав", "ustav"), ("Уредбa", "uredba"),
                                 ("Правилник", "pravilnik")]:
            self.assertEqual(pis.vrsta_akta(pis_vrsta), kljuc, pis_vrsta)

    def test_izbor_zakona_po_kljucu_vrste(self):
        redovi = [{"guid": f"g{i}", "vrsta": v, "naziv": v, "oblast_id": 1, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ"]}
                  for i, v in enumerate(["Царински закон", "Кривични законик", "Зaкoн", "Уставни закон", "Уредба"])]
        izbor = pis.izaberi(redovi, list(pis.VRSTE_ZAKONA))
        self.assertEqual({r["guid"] for r in izbor}, {"g0", "g1", "g2", "g3"})

    def test_slug(self):
        self.assertEqual(pis.latinica("Закон о држављанству"), "Zakon o državljanstvu")
        self.assertEqual(pis.slug("Закон о избору председника Републике"), "zakon-o-izboru-predsednika-republike")
        self.assertEqual(pis.slug("Закон о ђачким домовима"), "zakon-o-djackim-domovima")


def _akt(guid, naziv, glasnik):
    return {"id": pis.slug(naziv), "naziv": naziv, "glasnik": [{"broj": glasnik, "uloga": "osnovni"}],
            "izvori": {"pis": {"guid": guid}}}


class SpajanjeAkata(unittest.TestCase):
    def test_spaja_po_guidu_i_ne_brise(self):
        stari = [_akt("a" * 36, "Закон о А", "1/2020-1"), _akt("b" * 36, "Закон о Б", "2/2020-1")]
        novi = [_akt("c" * 36, "Закон о Ц", "3/2021-1"), {**_akt("a" * 36, "Закон о А", "1/2020-1"), "x": 1}]
        r = pis.spoji_akte(stari, novi)
        self.assertEqual([a["izvori"]["pis"]["guid"][0] for a in r], ["a", "b", "c"])
        self.assertEqual(r[0].get("x"), 1)

    def test_jedinstveni_id(self):
        dugi = "Закон о потврђивању Споразума између Владе Републике Србије и Владе " * 3
        r = pis.spoji_akte([], [_akt("a" * 36, dugi + "А", "1/2019-1"), _akt("b" * 36, dugi + "Б", "5/2020-1"),
                                _akt("c" * 36, dugi + "Ц", "6/2020-1")])
        ids = [a["id"] for a in r]
        self.assertEqual(len(set(ids)), 3, ids)
        self.assertTrue(ids[1].endswith("-2020") and ids[2].endswith("-6-2020-1"), ids)

    def test_id_je_trajan(self):
        prvi = pis.spoji_akte([], [_akt("a" * 36, "Закон о А", "1/2020-1"), _akt("b" * 36, "Закон о А", "2/2021-1")])
        drugi = pis.spoji_akte(prvi, [_akt("b" * 36, "Закон о А", "2/2021-1")])
        self.assertEqual([a["id"] for a in drugi], [a["id"] for a in prvi])


class SamoPdf(unittest.TestCase):
    def test_pdf_akti_i_kljuc(self):
        r = {"guid": None, "href": "https://pravno-informacioni-sistem.rs/viewPdf/410282", "hijerarhija": "1",
             "vrsta": "Закон", "naziv": "Закон о нечему", "glasnik": ["СФРЈ 47/1970-1172"], "grupa": None}
        redovi = [{**r, "href": "x/viewPdf/99", "vrsta": "Правилник", "naziv": "Правилник А",
                   "oblast_id": 4, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ"]},
                  {**r, "oblast_id": 1, "oblast_put": ["МЕЂУНАРОДНИ УГОВОРИ"]},
                  {**r, "oblast_id": 2, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ"]},
                  {**r, "href": "x/viewPdf/7", "oblast_id": 3, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ"]}]
        a = pis.pdf_akti(redovi)
        # prvo republički zakoni, pa zakoni u međunarodnim ugovorima, pa podzakonski akti
        self.assertEqual([x["reg_id"] for x in a], [7, 410282, 99])
        self.assertEqual([o["id"] for o in a[1]["oblasti"]], [1, 2])
        u = [pis.pdf_unos(x, None, 404) for x in a]
        self.assertEqual(pis.kljuc_akta(u[1]), "pdf:410282")
        ids = [x["id"] for x in pis.spoji_akte([], u)]
        self.assertEqual(len(set(ids)), 3, ids)

    def test_dugacak_pdf_reg_id_se_ne_odseca(self):
        baza = {"guid": None, "hijerarhija": "1", "vrsta": "Закон", "naziv": "Закон о истом",
                "glasnik": [], "grupa": None, "oblast_id": 1, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ"],
                "oblasti": [{"id": 1, "put": ["РЕПУБЛИЧКИ ПРОПИСИ"]}]}
        u1 = pis.pdf_unos({**baza, "reg_id": 123456789}, None, 200)
        u2 = pis.pdf_unos({**baza, "reg_id": 123456788}, None, 200)
        u3 = pis.pdf_unos({**baza, "reg_id": 123456787}, None, 200)
        ids = [x["id"] for x in pis.spoji_akte([], [u1, u2, u3])]
        self.assertEqual(len(set(ids)), 3, ids)
        self.assertTrue(ids[1].endswith("-pdf-123456788"), ids)
        self.assertTrue(ids[2].endswith("-pdf-123456787"), ids)

    def test_preuzmi_pdf_nastavak_bom_i_cuvanje_pri_prekidu(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            kes = root / "kes"
            reg = root / "registar"
            redovi = [
                {"guid": None, "href": "x/viewPdf/10", "hijerarhija": "1", "vrsta": "Закон",
                 "naziv": "Закон А", "glasnik": ["1/2020-1"], "grupa": None,
                 "oblast_id": 1, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ"]},
                {"guid": None, "href": "x/viewPdf/20", "hijerarhija": "1", "vrsta": "Закон",
                 "naziv": "Закон Б", "glasnik": ["2/2020-1"], "grupa": None,
                 "oblast_id": 1, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ"]},
                {"guid": None, "href": "x/viewPdf/30", "hijerarhija": "1", "vrsta": "Закон",
                 "naziv": "Закон Ц", "glasnik": ["3/2020-1"], "grupa": None,
                 "oblast_id": 1, "oblast_put": ["РЕПУБЛИЧКИ ПРОПИСИ"]},
            ]
            # 10 ima BOM ispred %PDF- (važeći PDF po ISO 32000), 20 je 404, 30 prekida budžetom
            m = LaznaMreza({
                "https://reg.pravno-informacioni-sistem.rs/robots.txt": (404, b""),
                f"{pis.REG}viewPdf?actId=10": (200, b"\xef\xbb\xbf%PDF-1.7\nbody"),
                f"{pis.REG}viewPdf?actId=20": (404, b"nema"),
                f"{pis.REG}viewPdf?actId=30": (200, b"%PDF-1.7\nok"),
            })
            with mock.patch.object(pis, "REGISTAR", reg), mock.patch("urllib.request.urlopen", m):
                k = mreza.Klijent(kes, pauza_s=0, odstupanje_s=0, dnevni_budzet=3,
                                  log=lambda *a: None, cekaj=lambda s: None)
                with self.assertRaises(mreza.SajtNedostupan):
                    pis.preuzmi_pdf(k, redovi, ["zakon"], kes)
                # Iako je prekinuto kod 30, 10 i 20 su sačuvani u pdf.jsonl/akti.jsonl i greske-pdf.jsonl
                pdf_unosi = pis.ucitaj_jsonl(reg / "pis" / "pdf.jsonl")
                self.assertEqual([pis.kljuc_akta(u) for u in pdf_unosi], ["pdf:10", "pdf:20"])
                self.assertEqual(pdf_unosi[0]["pokrivenost"], "pdf")
                self.assertEqual(len(pis.ucitaj_jsonl(reg / "pis" / "greske-pdf.jsonl")), 1)

                # Nastavak: 10 je već na disku i u oba registra, pa se ne čita ni ne preuzima ponovo
                k2 = mreza.Klijent(kes, pauza_s=0, odstupanje_s=0,
                                   log=lambda *a: None, cekaj=lambda s: None)
                orig_read = Path.read_bytes
                def bez_citanja_pdf(self):
                    if self.suffix == ".pdf":
                        raise AssertionError(f"ne sme čitati PDF sa diska: {self}")
                    return orig_read(self)
                with mock.patch.object(Path, "read_bytes", bez_citanja_pdf):
                    pis.preuzmi_pdf(k2, redovi, ["zakon"], kes)
                self.assertEqual(sum(1 for u in m.pozivi if "actId=10" in u), 1)
                self.assertEqual(sum(1 for u in m.pozivi if "actId=30" in u), 1)


class Sajt(unittest.TestCase):
    def test_sajt(self):
        self.assertEqual(mreza.sajt("https://reg.pravno-informacioni-sistem.rs/api/menu"), "pravno-informacioni-sistem.rs")
        self.assertEqual(mreza.sajt("https://www.parlament.gov.rs/x"), "parlament.gov.rs")
        self.assertEqual(mreza.sajt("https://www.srbija.gov.rs/"), "srbija.gov.rs")
        self.assertEqual(mreza.sajt("https://www.ustavni.sud.rs/"), "ustavni.sud.rs")


class _Odg(io.BytesIO):
    def __init__(self, url, status, telo):
        super().__init__(telo)
        self.status, self.headers, self._url = status, {}, url

    def geturl(self):
        return self._url

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class LaznaMreza:
    """Zamena za urlopen: odgovori po URL-u, broji pozive."""

    def __init__(self, odgovori):
        self.odgovori, self.pozivi = odgovori, []

    def __call__(self, req, timeout=None, context=None):
        url = req.full_url
        self.pozivi.append(url)
        status, telo = self.odgovori[url] if url in self.odgovori else (404, b"")
        if callable(status):
            status, telo = status()
        if status >= 400:
            raise urllib.error.HTTPError(url, status, "x", {}, io.BytesIO(telo))
        return _Odg(url, status, telo)


class Klijent(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.kes = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def klijent(self, **kw):
        return mreza.Klijent(self.kes, pauza_s=0, odstupanje_s=0, log=lambda *a: None,
                             cekaj=lambda s: None, **kw)

    def test_kesira_samo_200(self):
        u = "https://x.rs/a"
        m = LaznaMreza({u: (404, b"nema")})
        with mock.patch("urllib.request.urlopen", m):
            k = self.klijent()
            self.assertEqual(k.get(u).status, 404)
            self.assertEqual(k.get(u).status, 404)
        self.assertEqual(m.pozivi.count(u), 2)  # 404 nije keširan
        m.odgovori[u] = (200, b"ok")
        with mock.patch("urllib.request.urlopen", m):
            k = self.klijent()
            self.assertEqual(k.get(u).telo, b"ok")
            self.assertTrue(k.get(u).iz_kesa)
        self.assertEqual(m.pozivi.count(u), 3)

    def test_robots_iz_kesa(self):
        m = LaznaMreza({"https://x.rs/robots.txt": (200, b"User-agent: *\nDisallow: /tajno/\n"),
                        "https://x.rs/a": (200, b"ok")})
        with mock.patch("urllib.request.urlopen", m):
            k = self.klijent()
            k.get("https://x.rs/a")
            with self.assertRaises(mreza.ZabranjenoRobots):
                k.get("https://x.rs/tajno/b")
            self.klijent().dozvoljeno("https://x.rs/c")  # nov proces: robots iz keša
        self.assertEqual(m.pozivi.count("https://x.rs/robots.txt"), 1)

    def test_uzastopne_greske_po_sajtu_i_403(self):
        m = LaznaMreza({"https://x.rs/robots.txt": (404, b"")})
        for i in range(10):
            m.odgovori[f"https://x.rs/{i}"] = (403, b"blokirano")
        with mock.patch("urllib.request.urlopen", m):
            k = self.klijent(max_uzastopnih_gresaka=3)
            with self.assertRaises(mreza.SajtNedostupan):
                k.get("https://x.rs/0")
            with self.assertRaises(mreza.SajtNedostupan):
                k.get("https://x.rs/1")  # brojač je po sajtu: odmah posle jedne nove greške
        self.assertEqual(sum(1 for p in m.pozivi if p.endswith("/1")), 1)

    def test_prekinut_prenos_se_ponavlja(self):
        import http.client
        stanje = {"n": 0}

        def prvi_put_prekid():
            stanje["n"] += 1
            if stanje["n"] == 1:
                raise http.client.IncompleteRead(b"x" * 10, 5)
            return 200, b"%PDF-ok"

        m = LaznaMreza({"https://x.rs/robots.txt": (404, b""), "https://x.rs/a.pdf": (prvi_put_prekid, None)})
        with mock.patch("urllib.request.urlopen", m):
            o = self.klijent().get("https://x.rs/a.pdf", kes=False)
        self.assertEqual((o.status, o.telo), (200, b"%PDF-ok"))
        self.assertEqual(m.pozivi.count("https://x.rs/a.pdf"), 2)

    def test_dnevni_budzet(self):
        m = LaznaMreza({"https://x.rs/robots.txt": (404, b""), "https://x.rs/a": (200, b"1"),
                        "https://x.rs/b": (200, b"2")})
        with mock.patch("urllib.request.urlopen", m):
            k = self.klijent(dnevni_budzet=2)  # robots.txt + jedan zahtev
            k.get("https://x.rs/a")
            with self.assertRaises(mreza.SajtNedostupan):
                k.get("https://x.rs/b")

    def test_deljeni_budzet_dva_klijenta(self):
        m = LaznaMreza({"https://x.rs/robots.txt": (404, b""), "https://x.rs/a": (200, b"1"),
                        "https://x.rs/b": (200, b"2"), "https://x.rs/c": (200, b"3")})
        with mock.patch("urllib.request.urlopen", m):
            k1 = self.klijent(dnevni_budzet=3)
            k2 = self.klijent(dnevni_budzet=3)
            k1.get("https://x.rs/a")  # robots + a = 2
            k2.get("https://x.rs/b")  # robots iz keša, b = 3 (ne briše k1 brojač)
            with self.assertRaises(mreza.SajtNedostupan):
                k1.get("https://x.rs/c")  # vidi k2-ovo uvećanje sa diska


if __name__ == "__main__":
    unittest.main()
