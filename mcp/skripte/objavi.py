#!/usr/bin/env python3
"""Objava jednog izdanja korpusa: D1 (tekst + vektori), Worker i sajt zajedno, ili ništa.

Sajt (Cloudflare Pages), tekst u D1 (`serbianlaw-korpus`) i vektori za pretragu
grade se iz istog commit-a i nose isti **otisak korpusa** (`skripte/otisak.py`).
Vektori se računaju na laptopu (bge-m3), pa se izdanje objavljuje odavde, ne iz CI-a:

  1. provera: čist checkout, HEAD = origin/main (osim uz --dozvoli-granu);
  2. izgradnja: izgradi_indeks.py → korpus.sql, vektori_lokalno.py → vektori.sql,
     sajt/izgradi.py → sajt/dist; otisci sva tri moraju biti isti;
  3. R2: vektorski indeks (build/vektori_indeks.bin) pod novim ključem izdanja;
     D1: Time Travel bookmark, pa tekst i vektori. Upisuju se samo akti koji se
     razlikuju od onih u bazi (skripte/izmene.py), jer D1 naplaćuje upisane
     redove; cela baza se upisuje samo kad je prazna, kad se promeni šema ili
     uz --puna. Zatim provera broja redova i otisaka u produkcijskoj bazi;
  4. Worker (wrangler deploy);
  5. sajt (wrangler pages deploy; Pages prebacuje na novu verziju tek kad je
     ceo upload gotov).
Ako bilo koji korak od 3. do 5. padne, baza se vraća na bookmark, a Worker na
prethodnu verziju, pa sajt, baza i Worker ostaju na starom izdanju.
Na kraju se čeka da /api/v1/stanje na sajtu pokaže novi otisak (Worker kešira
stanje do 5 min), pa se iz R2 brišu indeksi starijih izdanja osim poslednja tri
(--zadrzi-r2).

Upotreba (iz mcp/, posle `npm ci`):
    python skripte/objavi.py --suvo                       # samo izgradnja i provera otisaka
    python skripte/objavi.py --python-vektori ..\\..\\SerbianLaw-vektori\\mcp\\.venv\\Scripts\\python.exe

Ovo menja produkciju: pokreće se samo uz izričitu potvrdu vlasnika projekta.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

MCP = Path(__file__).resolve().parent.parent
ROOT = MCP.parent
BUILD = MCP / "build"
sys.path.insert(0, str(MCP / "skripte"))
import izmene  # noqa: E402
import pun_d1  # noqa: E402

BAZA = "serbianlaw-korpus"
R2_BUCKET = "serbianlaw-vektori"
PAGES_PROJEKAT = "lawgika"
ADRESA = os.environ.get("ADRESA_SAJTA", "https://lawgika.pages.dev").rstrip("/")


class Neuspeh(RuntimeError):
    pass


def korak(naslov: str) -> None:
    print(f"\n== {naslov}", flush=True)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True, text=True).stdout.strip()


def pokreni(args: list[str], cwd: Path = MCP) -> None:
    r = subprocess.run(args, cwd=cwd)
    if r.returncode != 0:
        raise Neuspeh(f"{' '.join(map(str, args[:3]))} … izlaz {r.returncode}")


def proveri_git(dozvoli_granu: bool) -> str:
    if git("status", "--porcelain", "--untracked-files=no"):
        raise Neuspeh("checkout ima neusnimljene izmene; izdanje se gradi samo iz commit-a")
    head = git("rev-parse", "HEAD")
    git("fetch", "-q", "origin", "main")
    main = git("rev-parse", "origin/main")
    if head != main and not dozvoli_granu:
        raise Neuspeh(f"HEAD {head[:8]} nije origin/main {main[:8]}; objavljuje se samo spojeno stanje")
    return head


def wrangler_bin() -> str:
    """wrangler iz mcp/node_modules (ista verzija kao u CI-u), i za Pages koji se pokreće iz sajt/."""
    bin_ = MCP / "node_modules" / ".bin"
    return str(bin_ / ("wrangler.cmd" if os.name == "nt" else "wrangler"))


def otisak_iz_json(putanja: Path) -> str | None:
    return json.loads(putanja.read_text(encoding="utf-8")).get("otisak_korpusa")


def ulazi_iz_json(putanja: Path) -> str | None:
    return json.loads(putanja.read_text(encoding="utf-8")).get("otisak_ulaza")


def izgradi(python_vektori: str) -> str:
    korak("Izgradnja indeksa, vektora i sajta")
    pokreni([sys.executable, str(MCP / "skripte" / "izgradi_indeks.py")])
    pokreni([python_vektori, str(MCP / "skripte" / "vektori_lokalno.py")])
    pokreni([sys.executable, str(ROOT / "sajt" / "izgradi.py"), "--bez-indeksa"], cwd=ROOT)
    otisci = {
        "indeks (korpus.sql)": otisak_iz_json(BUILD / "statistika.json"),
        "vektori (vektori.sql)": otisak_iz_json(BUILD / "vektori_statistika.json"),
        "sajt (dist/stanje.json)": otisak_iz_json(ROOT / "sajt" / "dist" / "stanje.json"),
    }
    for k, v in otisci.items():
        print(f"  {k}: {v}")
    if None in otisci.values() or len(set(otisci.values())) != 1:
        raise Neuspeh("otisci izgradnje se razlikuju: sajt, tekst i vektori nisu iz istog izdanja")
    ulazi = {ulazi_iz_json(BUILD / "statistika.json"), ulazi_iz_json(ROOT / "sajt" / "dist" / "stanje.json")}
    if len(ulazi) != 1 or None in ulazi or any("+izmene" in u for u in ulazi):
        raise Neuspeh(f"otisak ulaza sajta i indeksa nije isti ili ima neusnimljenih izmena: {ulazi}")
    return next(iter(otisci.values()))


def d1_otisci() -> tuple[str | None, str | None]:
    upit = ("SELECT (SELECT vrednost FROM meta WHERE kljuc='otisak_korpusa') AS tekst, "
            "(SELECT vrednost FROM vektori_meta WHERE kljuc='otisak_korpusa') AS vektori")
    r = pun_d1.wrangler(["d1", "execute", BAZA, "--remote", "--json", "--command", upit], capture_output=True)
    if r.returncode != 0:
        raise Neuspeh("upit otisaka u D1 nije uspeo: " + (r.stderr or r.stdout)[-400:])
    red = json.loads(r.stdout[r.stdout.find("["):])[0]["results"][0]
    return red.get("tekst"), red.get("vektori")


def d1_upit(sql: str) -> list[dict] | None:
    r = pun_d1.izvrsi(BAZA, sql)
    return None if r is None else r.get("results", [])


def napuni_d1(deo: izmene.Deo, bookmark: str, puna: bool) -> None:
    """Upisuje jedan deo baze (tekst ili vektore): samo izmenjene akte, ili sve kad razlika nije moguća."""
    fajl = None if puna else izmene.pripremi(d1_upit, deo, BUILD)
    r = pun_d1.main([BAZA, str(fajl or BUILD / f"{deo.ime}.sql"), "--remote"])
    # pun_d1 beleži sopstveni bookmark pred svaki fajl; za ručni povratak važi onaj pre izdanja
    pun_d1.zapisi_povratak(BAZA, bookmark)
    if r != 0:
        raise Neuspeh(f"punjenje dela {deo.ime} nije uspelo")
    greske = izmene.razlike(d1_upit, deo, BUILD)
    if greske:
        raise Neuspeh(f"{deo.ime}: D1 nije jednaka izgradnji ({'; '.join(greske)})"
                      + ("" if puna else "; ako se ponovi, pokreni sa --puna"))


def posalji_r2_indeks() -> None:
    """build/vektori_indeks.bin → R2 pod ključem izdanja. Stari objekti ostaju (povratak na prethodno
    izdanje D1 i dalje nalazi svoj indeks); ključ je nov za svako izdanje, pa se ništa ne prepisuje."""
    kljuc = json.loads((BUILD / "vektori_statistika.json").read_text(encoding="utf-8"))["r2_kljuc"]
    r = pun_d1.wrangler(["r2", "object", "put", f"{R2_BUCKET}/{kljuc}", "--file", str(BUILD / "vektori_indeks.bin"),
                         "--content-type", "application/octet-stream", "--remote"])
    if r.returncode != 0:
        raise Neuspeh(f"slanje vektorskog indeksa u R2 ({kljuc}) nije uspelo")


R2_ISTORIJA = "vektori/istorija.json"  # ključevi objavljenih indeksa, od najstarijeg


def ocisti_r2(novi_kljuc: str, zadrzi: int) -> list[str]:
    """Posle uspešne objave: briše indekse starijih izdanja iz R2, osim poslednjih `zadrzi`
    (povratak D1 na bookmark prethodnog izdanja i dalje nalazi svoj indeks). Spisak objavljenih
    ključeva je u R2 (R2_ISTORIJA), jer wrangler nema listanje objekata. Vraća obrisane ključeve.
    Ne koristi R2 lifecycle pravilo po starosti: ono bi obrisalo i tekući indeks kad korpus miruje."""
    r = pun_d1.wrangler(["r2", "object", "get", f"{R2_BUCKET}/{R2_ISTORIJA}", "--pipe", "--remote"], capture_output=True)
    kljucevi: list[str] = []
    if r.returncode == 0:
        try:
            kljucevi = list(json.loads(r.stdout[r.stdout.find("{"):])["kljucevi"])
        except (ValueError, KeyError, TypeError):
            print("  UPOZORENJE: istorija indeksa u R2 nije čitljiva; počinje se iznova", file=sys.stderr)
    if novi_kljuc in kljucevi:
        kljucevi.remove(novi_kljuc)
    kljucevi.append(novi_kljuc)
    stari, ostaju = kljucevi[:-zadrzi], kljucevi[-zadrzi:]
    obrisani, neobrisani = [], []
    for k in stari:
        d = pun_d1.wrangler(["r2", "object", "delete", f"{R2_BUCKET}/{k}", "--remote"], capture_output=True)
        (obrisani if d.returncode == 0 else neobrisani).append(k)
    # neobrisani ostaju u spisku, pa ih briše sledeća objava
    istorija = BUILD / "vektori_istorija.json"
    istorija.write_text(json.dumps({"kljucevi": neobrisani + ostaju}, indent=1) + "\n", encoding="utf-8")
    w = pun_d1.wrangler(["r2", "object", "put", f"{R2_BUCKET}/{R2_ISTORIJA}", "--file", str(istorija),
                         "--content-type", "application/json", "--remote"], capture_output=True)
    if w.returncode != 0:
        print("  UPOZORENJE: istorija indeksa nije upisana u R2", file=sys.stderr)
    print(f"  R2: zadržano {len(ostaju)} izdanja, obrisano {len(obrisani)}"
          + (f", nije obrisano {len(neobrisani)}" if neobrisani else ""))
    return obrisani


def tekuca_verzija_workera() -> str | None:
    r = pun_d1.wrangler(["deployments", "list", "--json"], capture_output=True)
    try:
        lista = json.loads(r.stdout[r.stdout.find("["):])
        poslednji = max(lista, key=lambda d: d.get("created_on", ""))
        return poslednji["versions"][0]["version_id"]
    except (ValueError, KeyError, IndexError, TypeError):
        return None


def vrati(bookmark: str | None, worker_verzija: str | None, worker_promenjen: bool) -> None:
    korak("POVRATAK na prethodno izdanje")
    if bookmark:
        v = pun_d1.wrangler(["d1", "time-travel", "restore", BAZA, f"--bookmark={bookmark}"], input="y\n")
        print("  D1 vraćena" if v.returncode == 0 else
              f"  GREŠKA: D1 nije vraćena; ručno: npx wrangler d1 time-travel restore {BAZA} --bookmark={bookmark}")
    if worker_promenjen:
        if worker_verzija:
            v = pun_d1.wrangler(["rollback", worker_verzija, "-y", "--message", "objavi.py: povratak izdanja"])
            print("  Worker vraćen" if v.returncode == 0 else
                  f"  GREŠKA: Worker nije vraćen; ručno: npx wrangler rollback {worker_verzija}")
        else:
            print("  Worker: prethodna verzija nije poznata; ručno: npx wrangler rollback")


def procitaj_json(url: str) -> dict:
    # Cloudflare odbija podrazumevani „Python-urllib“ User-Agent sa 403, pa šaljemo svoj
    zahtev = urllib.request.Request(url, headers={"User-Agent": "serbianlaw-objavi/1.0", "Cache-Control": "no-cache"})
    with urllib.request.urlopen(zahtev, timeout=30) as o:
        return json.load(o)


def sacekaj_sajt(otisak: str, minuta: int) -> bool:
    korak(f"Provera sajta {ADRESA} (do {minuta} min, Worker kešira stanje)")
    rok = time.time() + minuta * 60
    while time.time() < rok:
        try:
            s = procitaj_json(f"{ADRESA}/api/v1/stanje")
            sajt = procitaj_json(f"{ADRESA}/stanje.json").get("otisak_korpusa")
            print(f"  api: {s.get('otisak_korpusa')}, vektori usklađeni: {s.get('vektori_uskladjeni')}, sajt: {sajt}")
            if s.get("otisak_korpusa") == otisak == sajt and s.get("vektori_uskladjeni"):
                return True
        except Exception as e:  # mreža ili prelazno stanje: pokušaj ponovo
            print(f"  još ne: {e}")
        time.sleep(30)
    return False


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--suvo", action="store_true", help="samo izgradnja i provera otisaka, bez produkcije")
    ap.add_argument("--python-vektori", default=sys.executable,
                    help="Python sa torch i sentence-transformers (za vektori_lokalno.py)")
    ap.add_argument("--dozvoli-granu", action="store_true", help="dozvoli HEAD koji nije origin/main (proba)")
    ap.add_argument("--bez-workera", action="store_true", help="ne deploy-uj Worker (samo podaci i sajt)")
    ap.add_argument("--puna", action="store_true",
                    help="obriši i ponovo upiši celu bazu umesto samo izmenjenih akata (više miliona upisanih redova)")
    ap.add_argument("--cekaj-min", type=int, default=7)
    ap.add_argument("--zadrzi-r2", type=int, default=3, help="koliko poslednjih indeksa izdanja ostaje u R2 (najmanje 2)")
    a = ap.parse_args(argv)
    if a.zadrzi_r2 < 2:
        print("GREŠKA: --zadrzi-r2 najmanje 2 (tekuće i prethodno izdanje, za povratak)", file=sys.stderr)
        return 2
    if a.dozvoli_granu and not a.suvo:
        print("GREŠKA: --dozvoli-granu samo uz --suvo (u produkciju ide samo origin/main)", file=sys.stderr)
        return 2

    if not a.suvo and not (MCP / "node_modules" / ".bin").exists():
        print("GREŠKA: nema mcp/node_modules; prvo `npm ci` u mcp/", file=sys.stderr)
        return 2
    bookmark, worker_verzija, worker_promenjen = None, None, False
    try:
        commit = proveri_git(a.dozvoli_granu)
        otisak = izgradi(a.python_vektori)
        print(f"\nIzdanje: commit {commit[:8]}, otisak {otisak[:16]}…")
        if a.suvo:
            print("Suvo: produkcija nije menjana.")
            return 0

        korak("R2: vektorski indeks (pre D1, da vektori_meta.r2_kljuc uvek pokazuje na postojeći objekat)")
        posalji_r2_indeks()

        korak("D1: tačka povratka i punjenje (tekst, pa vektori)")
        bookmark = pun_d1.bookmark(BAZA)
        pun_d1.zapisi_povratak(BAZA, bookmark)
        for deo in (izmene.KORPUS, izmene.VEKTORI):
            napuni_d1(deo, bookmark, a.puna)
        tekst, vektori = d1_otisci()
        if not (tekst == vektori == otisak):
            raise Neuspeh(f"otisci u D1 se ne slažu: tekst {tekst}, vektori {vektori}, izdanje {otisak}")

        if not a.bez_workera:
            korak("Worker")
            worker_verzija = tekuca_verzija_workera()
            worker_promenjen = True
            pokreni([wrangler_bin(), "deploy", "--env="])

        korak("Sajt (Pages)")
        # iz sajt/ (kao u CI-u): wrangler tamo nalazi functions/ i pages_build_output_dir = "dist"
        pokreni([wrangler_bin(), "pages", "deploy", "--project-name", PAGES_PROJEKAT, "--branch", "main",
                 "--commit-hash", commit], cwd=ROOT / "sajt")
    except (Exception, SystemExit, KeyboardInterrupt) as e:  # svaka greška posle bookmark-a vraća izdanje
        print(f"\nGREŠKA: {e!r}", file=sys.stderr)
        if not a.suvo:
            vrati(bookmark, worker_verzija, worker_promenjen)
        return 1

    if not sacekaj_sajt(otisak, a.cekaj_min):
        print("UPOZORENJE: sajt još ne pokazuje novo izdanje; proveri /api/v1/stanje i /stanje.json", file=sys.stderr)
        return 3
    print("\nIzdanje objavljeno: sajt, D1 i vektori imaju isti otisak.")
    korak(f"R2: čišćenje starih indeksa (ostaje poslednjih {a.zadrzi_r2})")
    try:
        kljuc = json.loads((BUILD / "vektori_statistika.json").read_text(encoding="utf-8"))["r2_kljuc"]
        ocisti_r2(kljuc, a.zadrzi_r2)
    except Exception as e:  # izdanje je objavljeno; čišćenje se ponavlja pri sledećoj objavi
        print(f"  UPOZORENJE: čišćenje R2 nije uspelo: {e!r}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
