#!/usr/bin/env python3
"""Ocena pretrage na srpskom bez Cloudflare-a (na laptopu, posle vektori_lokalno.py).

Za upite iz test/zlatni_upiti.json poredi:
  tekst        FTS5 (isti upit kao Worker)
  tacno        puni float32 vektori (gornja granica za model)
  kvantizovano binarno + int8 preračunavanje (ono što radi Worker)
  hibrid       tekst + kvantizovano, spojeno vaganim RRF-om (Worker: rezim=hibrid, TEZINA_TEKSTA)

Podrazumevani režim Workera je `semanticki` (= kvantizovano).

  python3 skripte/oceni_lokalno.py
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np

MCP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MCP / "skripte"))
from normalizacija import normalizuj  # noqa: E402
from vektori_zajednicko import MODEL, Model, binarno, int8, pretrazi_kvantizovano, pretrazi_tacno  # noqa: E402

BUILD = MCP / "build"


SINONIMI = json.loads((MCP / "podaci" / "sinonimi.json").read_text(encoding="utf-8"))
ZANEMARI = set(SINONIMI["zanemari_u_i_upitu"])


def _fraza(r: str) -> str:
    if r.isdigit():
        return f'"{r}"'
    if len(r) >= 5:
        return f'"{r[:max(4, len(r) - 2)]}"*'
    return f'"{r}"'


def fts_upit(upit: str, operator: str) -> str | None:
    """Ista pravila kao ftsUpit u src/normalizacija.ts (sa podaci/sinonimi.json)."""
    reci = [r for r in normalizuj(upit).split(" ") if len(r) > 1]
    if not reci:
        return None
    bitne = [r for r in reci if r not in ZANEMARI]
    reci = (bitne or reci)[:12]
    delovi = []
    for r in reci:
        # pretraga bez filtera akta: važe sve grupe (kao ftsUpit bez aktId)
        izrazi = [iz for g in SINONIMI["grupe"] if any(r.startswith(k) for k in g["koreni"]) for iz in g["izrazi"]]
        if not izrazi:
            delovi.append(_fraza(r))
            continue
        alt = []
        for iz in izrazi:
            d = [_fraza(x) for x in normalizuj(iz).split(" ") if len(x) > 1 and x not in ZANEMARI]
            alt.append(f"({' AND '.join(d)})" if len(d) > 1 else d[0])
        delovi.append(f"({' OR '.join([_fraza(r)] + alt)})")
    return f" {operator} ".join(delovi)


def fts(con: sqlite3.Connection, upit: str, k: int) -> list[str]:
    sql = ("SELECT o.id FROM odredbe_fts f JOIN odredbe o ON o.rb = f.rowid WHERE odredbe_fts MATCH ? "
           "ORDER BY bm25(odredbe_fts, 1.0, 1.5) LIMIT ?")
    rez = [r[0] for r in con.execute(sql, (fts_upit(upit, "AND"), k))]
    if len(rez) >= min(3, k):
        return rez
    dodatno = [r[0] for r in con.execute(sql, (fts_upit(upit, "OR"), k))]
    return (rez + [x for x in dodatno if x not in rez])[:k]


def rrf(tekst: list[str], vektori: list[str], k: int, tezina_teksta: float = 1.0) -> list[str]:
    """Isto kao Worker: RRF, tekstualni rang pomnožen sa TEZINA_TEKSTA."""
    skor: dict[str, float] = {}
    for tez, lista in ((tezina_teksta, tekst), (1.0, vektori)):
        for i, x in enumerate(lista):
            skor[x] = skor.get(x, 0) + tez / (60 + i + 1)
    return sorted(skor, key=lambda x: -skor[x])[:k]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--lazni", action="store_true")
    ap.add_argument("--uredjaj", default=None)
    ap.add_argument("--detalji", action="store_true", help="ispiši prvih 5 rezultata po upitu")
    ap.add_argument("--fp16", action="store_true", help="model u fp16 (samo GPU)")
    ap.add_argument("--tezine", default="1,0.5,0.3,0.15", help="težine teksta u hibridu koje se porede")
    args = ap.parse_args()

    stavovi = [json.loads(l) for l in (BUILD / "stavovi.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ids = [s["odredba_id"] for s in stavovi]
    V = np.load(BUILD / "vektori_f32.npy")
    assert len(V) == len(ids), "vektori_f32.npy ne odgovara stavovi.jsonl; ponovo pokreni vektori_lokalno.py"
    B, (Q, S) = binarno(V), int8(V)
    con = sqlite3.connect(BUILD / "korpus.sqlite")
    model = Model(args.model, args.uredjaj, args.lazni, args.fp16)
    upiti = json.loads((MCP / "test" / "zlatni_upiti.json").read_text(encoding="utf-8"))["upiti"]

    t0 = time.time()
    QV = model.ugradi([u["upit"] for u in upiti])
    t_upit = (time.time() - t0) / len(upiti)

    tezine = [float(x) for x in args.tezine.split(",")]
    rez: dict[str, list[list[str]]] = {"tekst": [], "tacno": [], "kvantizovano": []}
    for t in tezine:
        rez[f"hibrid t={t:g}"] = []
    for u, q in zip(upiti, QV):
        t = fts(con, u["upit"], 20)
        tacno = [ids[i] for i in pretrazi_tacno(q, V, 20)]
        kv = [ids[i] for i in pretrazi_kvantizovano(q, B, Q, S, 20)]
        rez["tekst"].append(t)
        rez["tacno"].append(tacno)
        rez["kvantizovano"].append(kv)
        for tz in tezine:
            rez[f"hibrid t={tz:g}"].append(rrf(t, kv, k=20, tezina_teksta=tz))
        if args.detalji:
            print(f"\n{u['upit']}  (očekivano {u['ocekivano']})")
            for r in ("tekst", "kvantizovano", f"hibrid t={tezine[0]:g}"):
                print(f"  {r:14s} {rez[r][-1][:5]}")

    print(f"\nModel: {model.ime}; upita: {len(upiti)}; vektora: {len(ids)}; vektor upita: {t_upit * 1000:.0f} ms")
    for ime, liste in rez.items():
        pog, mrr, prom = 0, 0.0, []
        for u, lista in zip(upiti, liste):
            poz = [lista[:10].index(e) for e in u["ocekivano"] if e in lista[:10]]
            if poz:
                pog += 1
                mrr += 1 / (min(poz) + 1)
            else:
                prom.append(u["upit"])
        print(f"{ime:15s} recall@10 = {pog}/{len(upiti)}   MRR = {mrr / len(upiti):.3f}")
        if prom:
            print(f"              promašaji: {' | '.join(prom)}")
    poklapanje = np.mean([len(set(a[:10]) & set(b[:10])) / 10 for a, b in zip(rez["tacno"], rez["kvantizovano"])])
    print(f"\nKvantizovano vs. tačno: prosečno {poklapanje * 100:.0f}% istih rezultata u prvih 10.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
