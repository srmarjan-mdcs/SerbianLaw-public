#!/usr/bin/env python3
"""Proba objave izmena nad lokalnom D1 (workerd), pre integracionih testova (test_lokalno.sh).

Lokalna D1 je već puna. Skripta je vraća u stanje kakvo bi bilo pre nekog izdanja (jedan akt ima drugačiji
tekst, jednog nema, a jedan je višak), pa pušta isti postupak kao objavi.py: otisci iz baze → izmene.sql →
provera. Integracioni testovi zatim rade nad bazom dobijenom kroz izmene.
"""
from __future__ import annotations

import json
import sqlite3
import sys

import pun_d1
from izmene import BUILD, KORPUS, OPSEG, VEKTORI, pripremi, razlike, sql_lit

BAZA = "serbianlaw-korpus"
IZMENJEN, NOV = "zinp", "zipr"  # akti na koje se oslanjaju i integracioni testovi


def upit(sql: str) -> list[dict] | None:
    r = pun_d1.wrangler(["d1", "execute", BAZA, "--env", "lokalno", "--local", "--json", "--command", sql],
                        capture_output=True)
    if r.returncode != 0:
        print((r.stdout + r.stderr)[-600:], file=sys.stderr)
        return None
    return json.loads(r.stdout[r.stdout.index("["):])[-1].get("results", [])


def main() -> int:
    con = sqlite3.connect(BUILD / "korpus.sqlite")
    baza = dict(con.execute("SELECT akt_id, baza FROM otisci_akata"))
    con.close()
    b, n = baza[IZMENJEN], baza[NOV]
    visak = min(set(range(OPSEG, 100 * OPSEG, OPSEG)) - set(baza.values()))
    staro = [
        f"UPDATE odredbe SET tekst = 'stari tekst' WHERE rb >= {b} AND rb < {b + OPSEG}",
        f"UPDATE otisci_akata SET otisci = json_set(otisci, '$.odredbe', 'staro') WHERE akt_id = {sql_lit(IZMENJEN)}",
        f"UPDATE otisci_vektora SET otisci = '{{\"vektori\": \"staro\"}}' WHERE akt_id = {sql_lit(IZMENJEN)}",
        f"DELETE FROM odredbe_fts WHERE rowid >= {n} AND rowid < {n + OPSEG}",
        *(f"DELETE FROM {t} WHERE {u(NOV, n)}" for d in (KORPUS, VEKTORI) for t, u in d.po_aktu.items()),
        *(f"DELETE FROM {t} WHERE akt_id = {sql_lit(NOV)}" for t in ("otisci_akata", "otisci_vektora")),
        f"INSERT INTO odredbe (rb, id, akt_id, clan_id, nivo, clan, tekst) VALUES ({visak}, 'visak/cl-1/st-1', 'visak', 'visak/cl-1', 'stav', '1', 'x')",
        f"INSERT INTO odredbe_fts (rowid, tekst, naslov) VALUES ({visak}, 'visakprobni', '')",
        f"INSERT INTO otisci_akata VALUES ('visak', {visak}, '{{\"odredbe\": \"x\"}}')",
    ]
    if upit("; ".join(staro)) is None:
        return 1
    for deo in (KORPUS, VEKTORI):
        if not razlike(upit, deo):
            print(f"GREŠKA: {deo.ime}: provera ne vidi da je baza stara", file=sys.stderr)
            return 1
        fajl = pripremi(upit, deo)
        if fajl is None or pun_d1.main([BAZA, str(fajl), "--lokalno"]) != 0:
            return 1
        greske = razlike(upit, deo)
        if greske:
            print(f"GREŠKA: {deo.ime}: " + "; ".join(greske), file=sys.stderr)
            return 1
    fts = upit("SELECT (SELECT count(*) FROM odredbe_fts WHERE odredbe_fts MATCH 'visakprobni') AS visak, "
               f"(SELECT count(*) FROM odredbe_fts WHERE odredbe_fts MATCH 'izbor*' AND rowid >= {n} AND rowid < {n + OPSEG}) AS nov")
    if not fts or fts[0]["visak"] != 0 or fts[0]["nov"] == 0:
        print(f"GREŠKA: indeks teksta posle izmena: {fts}", file=sys.stderr)
        return 1
    print("Objava izmena nad lokalnom D1: baza je jednaka izgradnji (ok).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
