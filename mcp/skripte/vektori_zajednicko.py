"""Zajedničko za lokalne vektore: model, kvantizacija, test vektori i pretraga.

Format mora da odgovara `src/vektori.ts`:
  * binarno: bit i = 1 ako je komponenta i > 0; bajt i // 8, bit i % 8 (LSB prvi)
  * int8:    q = round(v / max|v| * 127), skala = max|v| / 127, pa v ≈ q * skala
  * test vektori (bez modela): FNV-1a 32 nad UTF-8 tekstom → xorshift32 → [-1, 1] → normalizacija
"""
from __future__ import annotations

import numpy as np

MODEL = "BAAI/bge-m3"          # isti model kao @cf/baai/bge-m3 na Workers AI
DIM = 1024
BLOK = 256                     # vektora po redu u vektori_blokovi (32 KB, ispod 100 KB po SQL naredbi u D1)
KANDIDATA = 300                # koliko kandidata iz binarne pretrage ide na int8 preračunavanje


# --------------------------------------------------------------------------- model

class Model:
    def __init__(self, ime: str = MODEL, uredjaj: str | None = None, lazni: bool = False, fp16: bool = False):
        self.lazni = lazni
        # Keš je po imenu modela: fp16 vektori se ne mešaju sa float32.
        self.ime = "lazni-fnv-xorshift" if lazni else ime + ("@fp16" if fp16 else "")
        if not lazni:
            from sentence_transformers import SentenceTransformer  # teška zavisnost, samo kad treba
            self.m = SentenceTransformer(ime, device=uredjaj)
            if fp16:
                self.m.half()

    def ugradi(self, tekstovi: list[str], serija: int = 32) -> np.ndarray:
        if self.lazni:
            return np.stack([lazni_vektor(t) for t in tekstovi]) if tekstovi else np.zeros((0, DIM), np.float32)
        v = self.m.encode(tekstovi, batch_size=serija, normalize_embeddings=True,
                          convert_to_numpy=True, show_progress_bar=len(tekstovi) > 200)
        return v.astype(np.float32)


def fnv1a32(b: bytes) -> int:
    h = 0x811C9DC5
    for x in b:
        h ^= x
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def lazni_vektor(tekst: str) -> np.ndarray:
    """Deterministički pseudo-vektor (za testove bez modela); isti kao u src/vektori.ts."""
    x = fnv1a32(tekst.encode("utf-8")) or 1
    out = np.empty(DIM, np.float64)
    for i in range(DIM):
        x ^= (x << 13) & 0xFFFFFFFF
        x ^= x >> 17
        x ^= (x << 5) & 0xFFFFFFFF
        out[i] = x / 4294967296.0 * 2.0 - 1.0
    out /= np.linalg.norm(out)
    return out.astype(np.float32)


# --------------------------------------------------------------------------- kvantizacija

def binarno(v: np.ndarray) -> np.ndarray:
    """(n, DIM) float → (n, DIM/8) uint8."""
    return np.packbits(v > 0, axis=-1, bitorder="little")


def int8(v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m = np.abs(v).max(axis=-1, keepdims=True)
    m[m == 0] = 1
    q = np.round(v / m * 127).astype(np.int8)
    return q, (m[:, 0] / 127).astype(np.float32)


_POPCOUNT = np.array([bin(i).count("1") for i in range(256)], np.uint8)


def pretrazi_kvantizovano(upit: np.ndarray, bitovi: np.ndarray, q8: np.ndarray, skale: np.ndarray,
                          k: int = 10, kandidata: int = KANDIDATA, maska: np.ndarray | None = None) -> list[int]:
    """Ista logika kao Worker: Hamming nad binarnim vektorima, pa int8 preračunavanje."""
    ub = binarno(upit[None, :])[0]
    hamming = _POPCOUNT[np.bitwise_xor(bitovi, ub)].sum(axis=1).astype(np.int32)
    if maska is not None:
        hamming = np.where(maska, hamming, 10_000)
    n = min(kandidata, len(hamming))
    kand = np.argpartition(hamming, n - 1)[:n] if n < len(hamming) else np.arange(len(hamming))
    if maska is not None:
        kand = kand[maska[kand]]
    skor = (q8[kand].astype(np.float32) @ upit) * skale[kand]
    return [int(kand[i]) for i in np.argsort(-skor)[:k]]


def pretrazi_tacno(upit: np.ndarray, v: np.ndarray, k: int = 10) -> list[int]:
    return [int(i) for i in np.argsort(-(v @ upit))[:k]]
