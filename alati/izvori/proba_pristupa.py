#!/usr/bin/env python3
"""Proba pristupa izvorima propisa (pokreće se u GitHub Actions).

Za svaki izvor preuzima nekoliko stranica i robots.txt, čuva odgovore u
izlazni direktorijum i pravi izveštaj (`izvestaj.md`, `izvestaj.json`).
Za PIS dodatno preuzima JavaScript pakete jednostranične aplikacije i iz njih
izvlači putanje koje liče na API pozive, kao polaznu tačku za adapter.

Upotreba:
    python3 alati/izvori/proba_pristupa.py <izlazni_direktorijum>
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlparse

UA = "SerbianLaw-istrazivanje/0.1 (+https://github.com/srmarjan-mdcs/SerbianLaw-public)"
PAUZA_S = 2.0

PROBE = {
    "pis": [
        "https://www.pravno-informacioni-sistem.rs/",
        "https://www.pravno-informacioni-sistem.rs/robots.txt",
        "https://pravno-informacioni-sistem.gov.rs/",
        "https://propisi.pravno-informacioni-sistem.rs/",
        # konfiguracija SPA: base64 JSON sa osnovnim adresama servisa (window.env)
        "https://www.pravno-informacioni-sistem.rs/bandleportalconf.txt",
    ],
    "paragraf": [
        "https://www.paragraf.rs/robots.txt",
        "https://www.paragraf.rs/propisi.html",
        "https://www.paragraf.rs/propisi/zakon_o_lokalnim_izborima.html",
        "https://www.paragraf.rs/glasila/rs/sluzbeni-glasnik-republike-srbije.html",
        "https://www.paragraf.rs/glasila/rs/sluzbeni-glasnik-republike-srbije-43-2026.html",
    ],
    "skupstina": [
        "https://www.parlament.gov.rs/robots.txt",
        "https://www.parlament.gov.rs/akti/doneti-zakoni/doneti-zakoni.1033.html",
    ],
    "glasnik": [
        "https://www.slglasnik.com/",
        "https://www.slglasnik.com/robots.txt",
    ],
    "vlada": [
        "https://www.srbija.gov.rs/",
    ],
    "ustavni-sud": [
        "https://www.ustavni.sud.rs/",
    ],
}

API_RE = re.compile(r"""["'`](/(?:[A-Za-z0-9_\-]+/)*(?:api|Api|API|rest|service|services|eli|reg|SlGlasnikPortal)[A-Za-z0-9_\-/{}.?=&]*)["'`]""")
URL_RE = re.compile(r"""["'`](https?://[^"'`\s]{6,200})["'`]""")
HTTP_POZIV_RE = re.compile(r"""\.(get|post|put)\(\s*["'`]([^"'`]{2,200})["'`]""")
# osnovna adresa servisa + putanja, npr. this.baseREGApiUrl+"viewAct/"
KONKAT_RE = re.compile(r"""(base\w*ApiUrl|VUE_APP_API_\w+)\s*\+\s*["'`]([^"'`]{1,120})["'`]""")
ENV_DEF_RE = re.compile(r"window\.env\s*=|[\"'/](?:env|config)\.(?:js|json)[\"']")
SCRIPT_RE = re.compile(r"""<script[^>]*?\bsrc=["']?([^"'\s>]+)""", re.I)
LINK_JS_RE = re.compile(r"""<link[^>]+href=["']?([^"'\s>]+\.js)""", re.I)


def preuzmi(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "sr,en;q=0.5"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            telo = r.read()
            return {"url": url, "status": r.status, "konacni_url": r.geturl(),
                    "tip": r.headers.get("Content-Type"), "bajtova": len(telo),
                    "ms": int((time.time() - t0) * 1000), "telo": telo}
    except urllib.error.HTTPError as e:
        telo = e.read() if hasattr(e, "read") else b""
        return {"url": url, "status": e.code, "greska": str(e), "bajtova": len(telo),
                "ms": int((time.time() - t0) * 1000), "telo": telo}
    except Exception as e:  # mreža, TLS, DNS
        return {"url": url, "status": None, "greska": f"{type(e).__name__}: {e}",
                "ms": int((time.time() - t0) * 1000), "telo": b""}


def ime_fajla(url: str) -> str:
    p = urlparse(url)
    osnova = re.sub(r"[^A-Za-z0-9._-]+", "_", (p.netloc + p.path).strip("/"))[:120]
    return f"{osnova}_{hashlib.sha1(url.encode()).hexdigest()[:8]}"


def main() -> None:
    izlaz = Path(sys.argv[1])
    (izlaz / "odgovori").mkdir(parents=True, exist_ok=True)
    rezultati = []

    for izvor, urlovi in PROBE.items():
        for url in urlovi:
            r = preuzmi(url)
            telo = r.pop("telo")
            r["izvor"] = izvor
            if telo:
                f = izlaz / "odgovori" / ime_fajla(url)
                f.write_bytes(telo)
                r["fajl"] = f.name
            rezultati.append(r)
            print(f"{izvor:12} {r.get('status')!s:5} {r.get('bajtova', 0):>9} B  {url}  {r.get('greska', '')}")
            if telo and url.endswith("bandleportalconf.txt"):
                import base64
                try:
                    konf = json.loads(base64.b64decode(telo.strip()).decode("utf-8", "replace").replace("\r", "").replace("\n", ""))
                    (izlaz / "pis_konfiguracija.json").write_text(json.dumps(konf, ensure_ascii=False, indent=1))
                    for k, v in sorted(konf.items()):
                        print(f"  KONF {k} = {v}")
                except Exception as e:
                    print(f"  KONF greška: {e}")
            # mali tekstualni odgovori (robots.txt, PIS ljuska) idu u log radi pregleda
            if telo and (url.endswith("robots.txt") or (izvor == "pis" and len(telo) < 20000 and urlparse(url).path not in ("", "/"))):
                print("----- " + url)
                print(telo.decode("utf-8", "replace"))
                print("-----")
            # PIS je SPA: preuzmi JS pakete sa početne strane i traži API putanje
            if izvor == "pis" and telo and urlparse(url).path in ("", "/") and b"<script" in telo:
                html = telo.decode("utf-8", "replace")
                kandidati: set[str] = set()
                for src in SCRIPT_RE.findall(html) + LINK_JS_RE.findall(html):
                    js_url = urljoin(r.get("konacni_url") or url, src)
                    if urlparse(js_url).netloc and "googletagmanager" not in js_url:
                        time.sleep(PAUZA_S)
                        j = preuzmi(js_url)
                        jt = j.pop("telo")
                        j["izvor"] = "pis-js"
                        if jt:
                            fj = izlaz / "odgovori" / (ime_fajla(js_url) + ".js")
                            fj.write_bytes(jt)
                            j["fajl"] = fj.name
                            txt = jt.decode("utf-8", "replace")
                            kandidati.update(API_RE.findall(txt))
                            if "chunk-vendors" not in js_url:
                                # HTTP pozivi aplikacije: .get("…"), .post("…"), baseURL, axios.create
                                for m in HTTP_POZIV_RE.finditer(txt):
                                    kandidati.add(f"{m.group(1).upper()} {m.group(2)}")
                                for m in KONKAT_RE.finditer(txt):
                                    kandidati.add(f"{m.group(1)} + {m.group(2)}")
                                for m in ENV_DEF_RE.finditer(txt):
                                    print(f"  ENV {js_url.rsplit('/', 1)[-1]}: " + txt[max(0, m.start() - 200):m.end() + 400].replace(chr(10), " "))
                            kandidati.update(u for u in URL_RE.findall(txt) if "pravno" in u or "glasnik" in u)
                        rezultati.append(j)
                        print(f"{'pis-js':12} {j.get('status')!s:5} {j.get('bajtova', 0):>9} B  {js_url}")
                for k in sorted(kandidati):
                    print("  API? " + k)
                (izlaz / f"pis_api_kandidati_{ime_fajla(url)}.txt").write_text("\n".join(sorted(kandidati)) + "\n")
                print(f"  API kandidata: {len(kandidati)}")
            time.sleep(PAUZA_S)

    (izlaz / "izvestaj.json").write_text(json.dumps(rezultati, ensure_ascii=False, indent=1))
    redovi = ["| izvor | status | bajtova | URL | greška |", "|---|---|---|---|---|"]
    for r in rezultati:
        redovi.append(f"| {r['izvor']} | {r.get('status')} | {r.get('bajtova', 0)} | {r['url']} | {r.get('greska', '')} |")
    (izlaz / "izvestaj.md").write_text("\n".join(redovi) + "\n")


if __name__ == "__main__":
    main()
