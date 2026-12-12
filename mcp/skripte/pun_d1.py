#!/usr/bin/env python3
"""Puni D1 bazu velikim .sql fajlom u delovima, uz tačku povratka (D1 Time Travel).

wrangler ne čita fajl veći od ~512 MB (`korpus.sql` za sve zakone ima ~725 MB), a
uvoz u delovima nije atomski: prvi deo briše tabele (`DROP TABLE`), pa bi prekid
na pola ostavio bazu bez dela podataka. Zato:

  1. pre punjenja (samo --remote) beleži Time Travel bookmark baze i ispisuje
     naredbu za povratak (i u $GITHUB_STEP_SUMMARY, i u build/<baza>-povratak.txt);
  2. deli fajl na delove od --mb MB (skripte/podeli_sql.py, granica ispred naredbe);
  3. delove uvozi redom; deo se NE ponavlja (posle delimičnog uvoza ponavljanje bi
     palo na dupliranim ključevima);
  4. ako neki deo padne: sa --vrati-na-gresku vraća bazu na zabeleženi bookmark,
     inače samo ispisuje naredbu za povratak. Izlaz 1.

Upotreba (iz mcp/):
    python3 skripte/pun_d1.py serbianlaw-korpus build/korpus.sql --remote [--vrati-na-gresku]
    python3 skripte/pun_d1.py serbianlaw-korpus build/korpus.sql --lokalno     # --env lokalno --local
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

MCP = Path(__file__).resolve().parent.parent
PODELI = MCP / "skripte" / "podeli_sql.py"


def wrangler(args: list[str], **kw) -> subprocess.CompletedProcess:
    # na Windows-u je npx zapravo npx.cmd, koji subprocess bez shell=True ne nalazi sam
    npx = shutil.which("npx") or "npx"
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
    ap.add_argument("--mb", type=int, default=100, help="veličina dela u MB (wrangler ne čita > ~512 MB)")
    ap.add_argument("--vrati-na-gresku", action="store_true", help="ako deo padne, vrati bazu na bookmark")
    a = ap.parse_args(argv)

    povratak = None
    if a.remote:
        b = bookmark(a.baza)
        povratak = zapisi_povratak(a.baza, b)
    delovi = podeli(a.fajl, a.mb)
    mesto = ["--remote"] if a.remote else ["--env", "lokalno", "--local"]
    for i, d in enumerate(delovi, 1):
        print(f"[{i}/{len(delovi)}] {d.name} ({d.stat().st_size / 1e6:.0f} MB)", flush=True)
        r = wrangler(["d1", "execute", a.baza, *mesto, "--file", str(d), "-y"],
                     stdout=subprocess.DEVNULL if a.lokalno else None)
        if r.returncode != 0:
            print(f"GREŠKA: deo {d.name} nije uvezen; baza je delimično napunjena", file=sys.stderr)
            if povratak and a.vrati_na_gresku:
                print(f"Vraćam bazu: {povratak}", flush=True)
                v = wrangler(["d1", "time-travel", "restore", a.baza, f"--bookmark={b}"], input="y\n")
                if v.returncode != 0:
                    print(f"GREŠKA: povratak nije uspeo; ručno: {povratak}", file=sys.stderr)
            elif povratak:
                print(f"Za povratak: {povratak}", file=sys.stderr)
            return 1
    print(f"uvezeno delova: {len(delovi)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
