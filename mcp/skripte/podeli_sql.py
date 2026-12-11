"""Deli veliki .sql na delove od najviše ~N MB, po granicama naredbi (linija koja se završava sa ';').

D1 uvoz (`wrangler d1 execute --remote --file`) velikog fajla ume da pukne usred posla
("no poll() received"); manji delovi se uvoze jedan po jedan i mogu da se ponove.
Upotreba: python skripte/podeli_sql.py build/vektori.sql [--mb 200]  ->  build/vektori.001.sql, …
"""
import argparse
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("fajl", type=Path)
    ap.add_argument("--mb", type=int, default=200)
    a = ap.parse_args()
    for stari in a.fajl.parent.glob(f"{a.fajl.stem}.[0-9][0-9][0-9].sql"):
        stari.unlink()
    granica = a.mb * 1024 * 1024
    br, vel, out, napravljeni = 0, 0, None, []
    with a.fajl.open("rb") as f:
        for line in f:
            if out is None:
                br += 1
                p = a.fajl.with_name(f"{a.fajl.stem}.{br:03d}.sql")
                out = p.open("wb"); napravljeni.append(p); vel = 0
            out.write(line); vel += len(line)
            if vel >= granica and line.rstrip().endswith(b";"):
                out.close(); out = None
    if out:
        out.close()
    for p in napravljeni:
        print(p, p.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
