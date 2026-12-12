#!/usr/bin/env python3
"""Merenje: manji binarni indeks u memoriji Workera (PCA projekcija na B bitova).

Pun binarni indeks (1.024 bita = 128 B po stavu) za sve zakone ima ~80 MB i ne
staje pouzdano u izolat Workera (128 MB). Ovde se meri trostepena pretraga:

  1. PCA projekcija vektora na B dimenzija, znak → B bitova u memoriji; Hamming → N1 kandidata
  2. pun binarni vektor (1.024 bita) kandidata iz D1 → 300 kandidata (kao danas)
  3. int8 preračunavanje → top 10

i poredi sa tačnom pretragom (float32, kosinus) i sa današnjim postupkom (pun
binarni sken + int8). Upiti: zlatni upiti (ako se da model) i nasumični stavovi
kao upiti (bez samog stava).

Upotreba:
    python skripte/oceni_projekciju.py [--kes build/vektori_kes.sqlite] [--upita 300] [--bez-modela]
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
from vektori_zajednicko import binarno, int8  # noqa: E402

_POP = np.array([bin(i).count("1") for i in range(256)], np.uint8)


def ucitaj(kes: Path, ogranicenje: int | None) -> np.ndarray:
    c = sqlite3.connect(f"file:{kes.as_posix()}?mode=ro", uri=True)
    q = "SELECT v FROM kes" + (f" LIMIT {ogranicenje}" if ogranicenje else "")
    return np.stack([np.frombuffer(v, np.float32) for (v,) in c.execute(q)])


def pca(V: np.ndarray, b: int, uzorak: int = 50_000, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    S = V[rng.choice(len(V), min(uzorak, len(V)), replace=False)].astype(np.float64)
    mu = S.mean(axis=0)
    _, _, Wt = np.linalg.svd(S - mu, full_matrices=False)
    return mu.astype(np.float32), Wt[:b].astype(np.float32)


def bitovi_proj(V: np.ndarray, mu: np.ndarray, W: np.ndarray) -> np.ndarray:
    return np.packbits((V - mu) @ W.T > 0, axis=-1, bitorder="little")


def hamming(B: np.ndarray, q: np.ndarray, idx: np.ndarray | None = None) -> np.ndarray:
    X = B if idx is None else B[idx]
    return _POP[np.bitwise_xor(X, q)].sum(axis=1, dtype=np.int32)


def najmanjih(d: np.ndarray, n: int) -> np.ndarray:
    n = min(n, len(d))
    return np.argpartition(d, n - 1)[:n] if n < len(d) else np.arange(len(d))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--kes", type=Path, default=MCP / "build" / "vektori_kes.sqlite")
    ap.add_argument("--upita", type=int, default=300)
    ap.add_argument("--ogranicenje", type=int)
    ap.add_argument("--bitova", default="128,256,384,512")
    ap.add_argument("--kandidata1", default="1000,2000,4000")
    a = ap.parse_args(argv)

    t0 = time.time()
    V = ucitaj(a.kes, a.ogranicenje)
    print(f"vektora: {len(V)} ({time.time() - t0:.0f} s)", flush=True)
    Bpun = binarno(V)
    Q8, S8 = int8(V)
    rng = np.random.default_rng(1)
    upiti = rng.choice(len(V), a.upita, replace=False)

    def int8_top(q: np.ndarray, kand: np.ndarray, k: int = 10) -> np.ndarray:
        s = (Q8[kand].astype(np.float32) @ q) * S8[kand]
        return kand[np.argsort(-s)[:k]]

    tacno, danas = {}, {}
    for u in upiti:
        q = V[u]
        s = V @ q
        s[u] = -9
        tacno[u] = set(np.argsort(-s)[:10].tolist())
        d = hamming(Bpun, binarno(q[None])[0])
        d[u] = 9999
        danas[u] = set(int8_top(q, najmanjih(d, 300)).tolist()) - {u}

    def odziv(rez: dict) -> float:
        return float(np.mean([len(rez[u] & tacno[u]) / 10 for u in upiti]))

    print(f"danas (pun binarni sken 1.024 b + int8): odziv@10 {odziv(danas):.3f}, memorija {Bpun.nbytes / 1e6:.0f} MB")
    for b in map(int, a.bitova.split(",")):
        mu, W = pca(V, b)
        Bp = bitovi_proj(V, mu, W)
        for n1 in map(int, a.kandidata1.split(",")):
            rez = {}
            for u in upiti:
                q = V[u]
                d1 = hamming(Bp, bitovi_proj(q[None], mu, W)[0])
                d1[u] = 9999
                k1 = najmanjih(d1, n1)
                d2 = hamming(Bpun, binarno(q[None])[0], k1)
                k2 = k1[najmanjih(d2, 300)]
                rez[u] = set(int8_top(q, k2).tolist()) - {u}
            print(f"PCA {b:>3} b ({Bp.nbytes / 1e6:5.1f} MB) → {n1:>4} → 300 → int8: odziv@10 {odziv(rez):.3f}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
