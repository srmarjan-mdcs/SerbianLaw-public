#!/usr/bin/env python3
"""Puni D1 bazu velikim .sql fajlom u delovima, uz tačku povratka (D1 Time Travel).

wrangler ne čita fajl veći od ~512 MB (`korpus.sql` za sve zakone ima ~725 MB), a
uvoz u delovima nije atomski: prvi deo briše tabele (`DROP TABLE`), pa bi prekid
na pola ostavio bazu bez dela podataka. Zato:

  1. pre punjenja (samo --remote) beleži Time Travel bookmark baze i ispisuje
     naredbu za povratak (i u $GITHUB_STEP_SUMMARY, i u build/<baza>-povratak.txt);
  2. deli fajl na delove od --mb MB (skripte/podeli_sql.py, granica ispred naredbe);
  3. pre prvog dela (samo --remote) briše stare tabele naredbu po naredbu
     (`DROP TABLE` iz zaglavlja prvog dela), a veliku tabelu, ako DROP prekorači
     vremensko ograničenje D1, prvo prazni (u serijama, a FTS5 bez sadržaja sa
     `delete-all`): ceo DROP velike baze u istom
     uvozu sa 100 MB INSERT-a padao je sa „D1 DB storage operation exceeded timeout“;
  4. delove uvozi redom; neuspeo deo ponavlja do --pokusaja puta (D1 uvoz jednog
     fajla je atomski: posle greške baza je kao pre tog dela);
  5. ako neki deo i dalje padne: sa --vrati-na-gresku vraća bazu na zabeleženi bookmark,
     inače samo ispisuje naredbu za povratak. Izlaz 1.

Upotreba (iz mcp/):
    python3 skripte/pun_d1.py serbianlaw-korpus build/korpus.sql --remote [--vrati-na-gresku]
    python3 skripte/pun_d1.py serbianlaw-korpus build/korpus.sql --lokalno     # --env lokalno --local
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

MCP = Path(__file__).resolve().parent.parent
PODELI = MCP / "skripte" / "podeli_sql.py"


def wrangler(args: list[str], **kw) -> subprocess.CompletedProcess:
    # na Windows-u je npx zapravo npx.cmd, koji subprocess bez shell=True ne nalazi sam
    npx = shutil.which("npx") or "npx"
    # wrangler piše UTF-8 (emoji, ćirilica); bez encoding-a Windows čita izlaz kao cp1252 i
    # nit čitača pada sa UnicodeDecodeError (viđeno u čišćenju R2 u objavi.py)
    kw.setdefault("encoding", "utf-8")
    kw.setdefault("errors", "replace")
    return subprocess.run([npx, "wrangler", *args], cwd=MCP, text=True, **kw)


def bookmark(baza: str) -> str:
    r = wrangler(["d1", "time-travel", "info", baza, "--json"], capture_output=True)
    if r.returncode != 0:
        sys.stderr.write(r.stdout + r.stderr)
        raise SystemExit(f"GREŠKA: Time Travel bookmark za {baza} nije dobijen; baza se ne puni bez tačke povratka")
    # izlaz je JSON objekat sa poljem "bookmark" (wrangler 4); tolerišemo i upozorenja pre njega
    tekst = r.stdout[r.stdout.find("{"):]
    b = json.loads(tekst).get("bookmark") if tekst else None
    if not b:
        raise SystemExit(f"GREŠKA: neočekivan izlaz `d1 time-travel info`: {r.stdout!r}")
    return b


def zapisi_povratak(baza: str, b: str) -> str:
    naredba = f"npx wrangler d1 time-travel restore {baza} --bookmark={b}"
    poruka = f"Tačka povratka za `{baza}` (pre punjenja): `{b}`\n\nPovratak: `{naredba}`\n"
    print(poruka, flush=True)
    (MCP / "build").mkdir(exist_ok=True)
    (MCP / "build" / f"{baza}-povratak.txt").write_text(naredba + "\n", encoding="utf-8")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("### D1 " + poruka + "\n")
    return naredba


DROP_RE = re.compile(r"^DROP TABLE IF EXISTS (\w+);$", re.M)
SERIJA = 50_000  # redova po DELETE kad DROP velike tabele prekorači vreme


def izvrsi(baza: str, sql: str, pokusaja: int = 3) -> dict | None:
    """Jedna SQL naredba na produkcijskoj bazi; rezultat poslednjeg upita ili None posle svih pokušaja."""
    for p in range(1, pokusaja + 1):
        r = wrangler(["d1", "execute", baza, "--remote", "--json", "--command", sql], capture_output=True)
        if r.returncode == 0:
            try:
                return json.loads(r.stdout[r.stdout.index("["):])[-1]
            except (ValueError, IndexError):
                pass  # neočekivan izlaz računamo kao neuspeh pokušaja
        print(f"  pokušaj {p}/{pokusaja} nije uspeo: {sql[:60]}\n  {(r.stdout + r.stderr).strip()[-300:]}",
              file=sys.stderr, flush=True)
        if p < pokusaja:
            time.sleep(10 * p)
    return None


def postoji(baza: str, tabela: str) -> bool | None:
    r = izvrsi(baza, f"SELECT 1 AS ima FROM sqlite_master WHERE name = '{tabela}'")
    return None if r is None else bool(r.get("results"))


def obrisi_tabele(baza: str, prvi_deo: Path) -> bool:
    """DROP TABLE iz zaglavlja prvog dela, jedna po jedna. Kad DROP ne uspe (a tabela je i dalje tu),
    tabela se prvo prazni: obična u serijama (DELETE … LIMIT preko rowid-a), FTS5 bez sadržaja
    (content='') naredbom 'delete-all', jer DELETE nad njom SQLite ne dozvoljava; pa se ponovo briše."""
    with prvi_deo.open(encoding="utf-8") as f:
        zaglavlje = f.read(64_000)
    for t in DROP_RE.findall(zaglavlje):
        print(f"  DROP {t}", flush=True)
        if izvrsi(baza, f"DROP TABLE IF EXISTS {t}", pokusaja=1) is not None:
            continue
        ima = postoji(baza, t)  # DROP je možda uspeo na serveru iako je klijent dobio grešku
        if ima is None:
            return False
        if not ima:
            continue
        if re.search(rf"^CREATE VIRTUAL TABLE {t} USING fts5\(", zaglavlje, re.M):
            if izvrsi(baza, f"INSERT INTO {t}({t}) VALUES('delete-all')") is None:
                return False
        else:
            while True:
                r = izvrsi(baza, f"DELETE FROM {t} WHERE rowid IN (SELECT rowid FROM {t} LIMIT {SERIJA})")
                if r is None:
                    return False
                if not r.get("meta", {}).get("changes"):
                    break
        if izvrsi(baza, f"DROP TABLE IF EXISTS {t}") is None:
            return False
    return True


def podeli(fajl: Path, mb: int) -> list[Path]:
    subprocess.run([sys.executable, str(PODELI), str(fajl), "--mb", str(mb)], check=True, stdout=subprocess.DEVNULL)
    delovi = sorted(fajl.parent.glob(f"{fajl.stem}.[0-9][0-9][0-9].sql"))
    if not delovi:
        raise SystemExit(f"GREŠKA: {fajl} nije podeljen")
    return delovi


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("baza")
    ap.add_argument("fajl", type=Path)
    gde = ap.add_mutually_exclusive_group(required=True)
    gde.add_argument("--remote", action="store_true", help="produkcijska baza (uz Time Travel bookmark)")
    gde.add_argument("--lokalno", action="store_true", help="lokalna baza (--env lokalno --local), bez bookmark-a")
    ap.add_argument("--mb", type=int, default=50, help="veličina dela u MB (wrangler ne čita > ~512 MB)")
    ap.add_argument("--vrati-na-gresku", action="store_true", help="ako deo padne, vrati bazu na bookmark")
    ap.add_argument("--pokusaja", type=int, default=3, help="koliko puta pokušati uvoz jednog dela")
    a = ap.parse_args(argv)

    povratak = None
    if a.remote:
        b = bookmark(a.baza)
        povratak = zapisi_povratak(a.baza, b)
    delovi = podeli(a.fajl, a.mb)
    mesto = ["--remote"] if a.remote else ["--env", "lokalno", "--local"]
    def neuspeh(poruka: str) -> int:
        print(f"GREŠKA: {poruka}; baza je delimično napunjena", file=sys.stderr)
        if povratak and a.vrati_na_gresku:
            print(f"Vraćam bazu: {povratak}", flush=True)
            v = wrangler(["d1", "time-travel", "restore", a.baza, f"--bookmark={b}"], input="y\n")
            if v.returncode != 0:
                print(f"GREŠKA: povratak nije uspeo; ručno: {povratak}", file=sys.stderr)
        elif povratak:
            print(f"Za povratak: {povratak}", file=sys.stderr)
        return 1

    if a.remote and not obrisi_tabele(a.baza, delovi[0]):
        return neuspeh("stare tabele nisu obrisane")
    for i, d in enumerate(delovi, 1):
        print(f"[{i}/{len(delovi)}] {d.name} ({d.stat().st_size / 1e6:.0f} MB)", flush=True)
        for p in range(1, a.pokusaja + 1):
            r = wrangler(["d1", "execute", a.baza, *mesto, "--file", str(d), "-y"],
                         stdout=subprocess.DEVNULL if a.lokalno else None)
            if r.returncode == 0:
                break
            if p < a.pokusaja:
                print(f"  pokušaj {p}/{a.pokusaja} nije uspeo, ponavljam za {30 * p} s", file=sys.stderr, flush=True)
                time.sleep(30 * p)
        if r.returncode != 0:
            return neuspeh(f"deo {d.name} nije uvezen ni posle {a.pokusaja} pokušaja")
    print(f"uvezeno delova: {len(delovi)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
