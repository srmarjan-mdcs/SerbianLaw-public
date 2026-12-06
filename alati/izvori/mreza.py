"""Zajednički HTTP modul za sve izvore (plan, odeljak 3.6).

Svaki adapter (PIS, paragraf.rs, …) šalje zahteve isključivo kroz `Klijent`,
pa se pravila pažljivog pristupa ne mogu zaobići:

- robots.txt se čita pre prvog zahteva prema domenu (iz keša ako je mlađi od
  7 dana) i poštuje se: zabranjene putanje se ne preuzimaju, a `Crawl-delay`
  se primenjuje;
- najviše jedan zahtev istovremeno (modul je sinhron) i najmanje `pauza_s`
  sekundi između dva zahteva prema istom sajtu, uz nasumično odstupanje;
  vreme poslednjeg zahteva se čuva na disku, pa važi i posle ponovnog
  pokretanja;
- opcioni dnevni budžet zahteva po sajtu (`dnevni_budzet`);
- keš na disku, ali samo za uspešne odgovore (200): greška se nikad ne pamti,
  pa se posle prekida pokušava ponovo;
- povlačenje pri 403/429/5xx/isteku vremena (eksponencijalno, uz
  `Retry-After`); uzastopne greške se broje po sajtu, ne po URL-u, i posle
  `max_uzastopnih_gresaka` baca se `SajtNedostupan` i posao staje; nema
  zaobilaženja blokada;
- iskren User-Agent; TLS provera je uvek uključena, a
  `certs/sectigo-dv-r36.pem` dopunjuje sistemske korene.

Modul namerno nije nazvan `http.py`: tako bi zasenio standardni paket `http`
kad se skripta pokreće iz ovog direktorijuma.
"""
from __future__ import annotations

import contextlib
import hashlib
import http.client
import json
import os
import random
import ssl
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

KOREN_REPOA = Path(__file__).resolve().parents[2]
UA = "SerbianLaw-istrazivanje/0.2 (+https://github.com/srmarjan-mdcs/SerbianLaw-public)"
DODATNI_CA = KOREN_REPOA / "certs" / "sectigo-dv-r36.pem"
ROBOTS_TTL_S = 7 * 24 * 3600

# Statusi koji znače preopterećenje ili blokadu: povlačenje, brojanje po sajtu.
PRIVREMENI = {403, 408, 425, 429, 500, 502, 503, 504}
# Dvodelni javni sufiksi u Srbiji (www.parlament.gov.rs → parlament.gov.rs).
DVODELNI_SUFIKSI = {"gov.rs", "co.rs", "org.rs", "edu.rs", "ac.rs", "in.rs", "sud.rs",
                    "upr.srb", "org.srb", "pr.rs"}


class SajtNedostupan(RuntimeError):
    """Sajt uporno vraća greške, ograničava nas ili je potrošen budžet: posao staje."""


class ZabranjenoRobots(RuntimeError):
    """Putanja je zabranjena u robots.txt."""


@dataclass
class Odgovor:
    url: str
    status: int
    zaglavlja: dict
    telo: bytes
    iz_kesa: bool

    def json(self):
        return json.loads(self.telo.decode("utf-8-sig"))

    def tekst(self) -> str:
        return self.telo.decode("utf-8-sig", errors="replace")


def _ssl_kontekst() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    ccr = Path.home() / ".ccr" / "ca-bundle.crt"  # okruženje sa agent proksijem
    if ccr.exists():
        ctx.load_verify_locations(str(ccr))
    if DODATNI_CA.exists():
        ctx.load_verify_locations(str(DODATNI_CA))
    return ctx


def sajt(url: str) -> str:
    """Ključ za ograničenje ritma: registrovani domen. PIS ima više poddomena,
    a dogovor je 1 zahtev na 5 s po sajtu, ne po poddomenu."""
    host = (urlparse(url).hostname or "").lower()
    delovi = host.split(".")
    n = 3 if ".".join(delovi[-2:]) in DVODELNI_SUFIKSI else 2
    return ".".join(delovi[-n:]) if len(delovi) >= n else host


@contextlib.contextmanager
def _zakljucaj_fajl(putanja: Path):
    """Međuprocesno zaključavanje na nivou keša: sprečava paralelne zahteve,
    prebrisavanje dnevnog budžeta i sudare na `.tmp` fajlu."""
    putanja.parent.mkdir(parents=True, exist_ok=True)
    with open(putanja, "a+b") as f:
        if sys.platform == "win32":
            import msvcrt
            f.seek(0)
            if putanja.stat().st_size == 0:
                f.write(b"0")
                f.flush()
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


class Klijent:
    def __init__(self, kes: Path, pauza_s: float = 5.0, odstupanje_s: float = 1.5,
                 max_uzastopnih_gresaka: int = 6, dnevni_budzet: int | None = None,
                 log=print, cekaj=time.sleep):
        self.kes = Path(kes)
        (self.kes / "odgovori").mkdir(parents=True, exist_ok=True)
        self.pauza_s = pauza_s
        self.odstupanje_s = odstupanje_s
        self.max_gresaka = max_uzastopnih_gresaka
        self.dnevni_budzet = dnevni_budzet
        self.log = log
        self._spavaj = cekaj
        self.ctx = _ssl_kontekst()
        self._robots: dict[str, urllib.robotparser.RobotFileParser] = {}
        self._uzastopne: dict[str, int] = {}
        self._stanje_fajl = self.kes / "poslednji_zahtev.json"
        self._lock_fajl = self.kes / ".mreza.lock"
        self._poslednji: dict[str, float] = {}
        self._budzet: dict[str, dict] = {}
        self._ucitaj_stanje()
        self.broj_mreznih = 0

    def _ucitaj_stanje(self):
        try:
            st = json.loads(self._stanje_fajl.read_text("utf-8"))
        except (OSError, ValueError):
            st = {}
        if not isinstance(st, dict):
            st = {}
        # stari format: {sajt: vreme}
        poslednji = st.get("poslednji", st if "poslednji" not in st else {})
        budzet = st.get("budzet", {})  # {sajt: {"dan": "YYYY-MM-DD", "broj": n}}
        if isinstance(poslednji, dict):
            for k, v in poslednji.items():
                if isinstance(v, (int, float)):
                    self._poslednji[k] = max(self._poslednji.get(k, 0), v)
        if isinstance(budzet, dict):
            dan = time.strftime("%Y-%m-%d")
            for k, v in budzet.items():
                if isinstance(v, dict) and v.get("dan") == dan:
                    cur = self._budzet.get(k)
                    if not cur or cur.get("dan") != dan or v.get("broj", 0) > cur.get("broj", 0):
                        self._budzet[k] = dict(v)

    # ---- ritam i budžet ----------------------------------------------------
    def _sacekaj(self, s: str, minimum: float):
        self._ucitaj_stanje()
        cilj = self._poslednji.get(s, 0) + minimum + random.uniform(0, self.odstupanje_s)
        while (ostalo := cilj - time.time()) > 0:
            self._spavaj(min(ostalo, 60))

    def _proveri_budzet(self, s: str):
        if not self.dnevni_budzet:
            return
        self._ucitaj_stanje()
        b = self._budzet.get(s)
        if b and b["dan"] == time.strftime("%Y-%m-%d") and b["broj"] >= self.dnevni_budzet:
            raise SajtNedostupan(f"{s}: potrošen dnevni budžet od {self.dnevni_budzet} zahteva")

    def _zabelezi(self, s: str):
        self._ucitaj_stanje()
        self._poslednji[s] = time.time()
        dan = time.strftime("%Y-%m-%d")
        b = self._budzet.get(s)
        self._budzet[s] = {"dan": dan, "broj": (b["broj"] + 1) if b and b["dan"] == dan else 1}
        tmp = self._stanje_fajl.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps({"poslednji": self._poslednji, "budzet": self._budzet}), "utf-8")
        os.replace(tmp, self._stanje_fajl)

    # ---- robots.txt --------------------------------------------------------
    def _robots_za(self, url: str):
        p = urlparse(url)
        koren = f"{p.scheme}://{p.netloc}"
        if koren in self._robots:
            return self._robots[koren]
        rurl = koren + "/robots.txt"
        k = self._kljuc("GET", rurl, None)
        o = self._iz_kesa(k)
        if o is None or time.time() - k.with_suffix(".json").stat().st_mtime > ROBOTS_TTL_S:
            o = self._mrezni("GET", rurl, None, {})
            if o.status in (200, 404, 410):  # 404: nema robots.txt, i to vredi zapamtiti
                self._u_kes(k, o, "GET", None)
        rp = urllib.robotparser.RobotFileParser(rurl)
        if o.status == 200 and b"<html" not in o.telo[:500].lower():
            rp.parse(o.tekst().splitlines())
        elif o.status in (200, 404, 410):
            rp.parse([])  # nema robots.txt (ili SPA vraća HTML): sve je dozvoljeno
        else:
            raise SajtNedostupan(f"robots.txt za {koren} vraća {o.status}; ne nastavljamo bez njega")
        self._robots[koren] = rp
        return rp

    def dozvoljeno(self, url: str) -> bool:
        return self._robots_za(url).can_fetch(UA, url)

    # ---- keš ---------------------------------------------------------------
    def _kljuc(self, metod: str, url: str, telo: bytes | None) -> Path:
        h = hashlib.sha256(f"{metod} {url}\n".encode() + (telo or b"")).hexdigest()
        return self.kes / "odgovori" / h[:2] / h

    def _iz_kesa(self, k: Path) -> Odgovor | None:
        meta = k.with_suffix(".json")
        if not meta.exists():
            return None
        m = json.loads(meta.read_text("utf-8"))
        return Odgovor(m["url"], m["status"], m["zaglavlja"], k.with_suffix(".bin").read_bytes(), True)

    def _u_kes(self, k: Path, o: Odgovor, metod: str, telo: bytes | None):
        k.parent.mkdir(parents=True, exist_ok=True)
        k.with_suffix(".bin").write_bytes(o.telo)
        m = {"url": o.url, "metod": metod, "status": o.status, "zaglavlja": o.zaglavlja,
             "telo_zahteva": telo.decode("utf-8", "replace") if telo else None,
             "sha256": hashlib.sha256(o.telo).hexdigest(),
             "preuzeto": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        tmp = k.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(m, ensure_ascii=False), "utf-8")
        os.replace(tmp, k.with_suffix(".json"))  # .json poslednji: znak da je unos ceo

    # ---- javni API ---------------------------------------------------------
    def get(self, url: str, **kw) -> Odgovor:
        return self.zahtev("GET", url, **kw)

    def post_json(self, url: str, podaci, **kw) -> Odgovor:
        telo = json.dumps(podaci, ensure_ascii=False, separators=(",", ":")).encode()
        return self.zahtev("POST", url, telo=telo,
                           zaglavlja={"Content-Type": "application/json"}, **kw)

    def zahtev(self, metod: str, url: str, telo: bytes | None = None,
               zaglavlja: dict | None = None, kes: bool = True) -> Odgovor:
        """Vraća odgovor; u keš ide samo status 200. Trajni 4xx (npr. 404) se vraća
        pozivaocu bez keširanja; privremene greške se ponavljaju (`_mrezni`)."""
        k = self._kljuc(metod, url, telo)
        if kes and (o := self._iz_kesa(k)) and o.status == 200:
            return o  # stariji keš je mogao da sadrži i greške: njih ne vraćamo
        if not self.dozvoljeno(url):
            raise ZabranjenoRobots(url)
        o = self._mrezni(metod, url, telo, zaglavlja or {})
        if kes and o.status == 200:
            self._u_kes(k, o, metod, telo)
        return o

    def _mrezni(self, metod, url, telo, zaglavlja) -> Odgovor:
        s = sajt(url)
        pokusaj = 0
        while True:
            minimum = self.pauza_s
            rp = self._robots.get(f"{urlparse(url).scheme}://{urlparse(url).netloc}")
            if rp is not None and (cd := rp.crawl_delay(UA)):
                minimum = max(minimum, float(cd))
            h = {"User-Agent": UA, "Accept": "application/json, text/plain, */*",
                 "Accept-Language": "sr,en;q=0.5", **zaglavlja}
            req = urllib.request.Request(url, data=telo, method=metod, headers=h)
            retry_after = None
            with _zakljucaj_fajl(self._lock_fajl):
                self._proveri_budzet(s)
                self._sacekaj(s, minimum)
                try:
                    with urllib.request.urlopen(req, timeout=60, context=self.ctx) as r:
                        o = Odgovor(r.geturl(), r.status, dict(r.headers), r.read(), False)
                except urllib.error.HTTPError as e:
                    try:
                        telo_greske = e.read() or b""
                    except (http.client.HTTPException, OSError):
                        telo_greske = b""
                    o = Odgovor(url, e.code, dict(e.headers or {}), telo_greske, False)
                    retry_after = (e.headers or {}).get("Retry-After")
                except (urllib.error.URLError, http.client.HTTPException, TimeoutError,
                        ConnectionError, ssl.SSLError) as e:  # npr. IncompleteRead: prekinut prenos
                    o = None
                    self.log(f"  ! {s}: {e!r}")
                finally:
                    self._zabelezi(s)
                    self.broj_mreznih += 1

            if o is not None and o.status not in PRIVREMENI:
                if o.status < 400:
                    self._uzastopne[s] = 0
                return o
            # greška: broji se po sajtu, preko svih URL-ova
            self._uzastopne[s] = self._uzastopne.get(s, 0) + 1
            pokusaj += 1
            opis = o.status if o else "mreža"
            if self._uzastopne[s] >= self.max_gresaka:
                raise SajtNedostupan(f"{s}: {self._uzastopne[s]} uzastopnih grešaka "
                                     f"(poslednja: {opis}) za {url}")
            cekaj = min(30 * 2 ** (self._uzastopne[s] - 1), 1800)
            if retry_after and str(retry_after).isdigit():
                cekaj = max(cekaj, int(retry_after))
            self.log(f"  ! {s}: {opis}, pauza {cekaj} s (greška {self._uzastopne[s]} zaredom)")
            self._spavaj(cekaj)
