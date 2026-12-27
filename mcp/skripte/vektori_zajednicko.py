"""Zajedničko za lokalne vektore: model, kvantizacija, test vektori i pretraga.

Format mora da odgovara `src/vektori.ts`:
  * binarno: bit i = 1 ako je komponenta i > 0; bajt i // 8, bit i % 8 (LSB prvi)
  * int8:    q = round(v / max|v| * 127), skala = max|v| / 127, pa v ≈ q * skala
  * test vektori (bez modela): FNV-1a 32 nad UTF-8 tekstom → xorshift32 → [-1, 1] → normalizacija
"""
from __future__ import annotations

import json
import struct

import numpy as np

MODEL = "BAAI/bge-m3"          # isti model kao @cf/baai/bge-m3 na Workers AI
DIM = 1024
BLOK = 256                     # vektora po redu u vektori_blokovi (32 KB, ispod 100 KB po SQL naredbi u D1)
# bge-m3 prima do 8.192 tokena, ali stavovi duži od ~1.000 tokena (prilozi i tabele ugovora,
# 0,1% stavova) na GPU-u od 4 GB traju satima; za pretragu je dovoljan početak stava
MAX_TOKENA = 1024
# Binarni indeks u memoriji Workera: PCA projekcija na PROJ_BITOVA bitova (32 B po stavu
# umesto 128 B), Hamming → KANDIDATA1, pa pun binarni (1.024 b iz D1) → KANDIDATA, pa int8.
# Meri se sa skripte/oceni_projekciju.py i skripte/oceni_siroko.py.
PROJ_BITOVA = 256
KANDIDATA1 = 5000
KANDIDATA = 300                # koliko kandidata iz binarne pretrage ide na int8 preračunavanje


# --------------------------------------------------------------------------- model

class Model:
    def __init__(self, ime: str = MODEL, uredjaj: str | None = None, lazni: bool = False, fp16: bool = False,
                 max_tokena: int | None = None):
        self.lazni = lazni
        max_tokena = MAX_TOKENA if max_tokena is None else max_tokena
        # Keš je po imenu modela: fp16 i skraćeni vektori se ne mešaju sa punim float32.
        self.ime = ("lazni-fnv-xorshift" if lazni else ime + ("@fp16" if fp16 else "")
                    + (f"@max{max_tokena}" if max_tokena else ""))
        if not lazni:
            from sentence_transformers import SentenceTransformer  # teška zavisnost, samo kad treba
            self.m = SentenceTransformer(ime, device=uredjaj)
            if max_tokena:
                self.m.max_seq_length = max_tokena
            if fp16:
                self.m.half()

    def ugradi(self, tekstovi: list[str], serija: int = 32) -> np.ndarray:
        if self.lazni:
            return lazni_vektori(tekstovi)
        v = self.m.encode(tekstovi, batch_size=serija, normalize_embeddings=True,
                          convert_to_numpy=True, show_progress_bar=len(tekstovi) > 200)
        return v.astype(np.float32)


def fnv1a32(b: bytes) -> int:
    h = 0x811C9DC5
    for x in b:
        h ^= x
        h = (h * 0x01000193) & 0xFFFFFFFF
    return h


def lazni_vektori(tekstovi: list[str]) -> np.ndarray:
    """Deterministički pseudo-vektori (za testove bez modela); isti kao u src/vektori.ts."""
    x = np.array([fnv1a32(t.encode("utf-8")) or 1 for t in tekstovi], np.uint32)
    out = np.empty((len(tekstovi), DIM), np.float64)
    for i in range(DIM):
        x ^= x << np.uint32(13)
        x ^= x >> np.uint32(17)
        x ^= x << np.uint32(5)
        out[:, i] = x / 4294967296.0 * 2.0 - 1.0
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    return out.astype(np.float32)


def lazni_vektor(tekst: str) -> np.ndarray:
    return lazni_vektori([tekst])[0]


# --------------------------------------------------------------------------- kvantizacija

def binarno(v: np.ndarray) -> np.ndarray:
    """(n, DIM) float → (n, DIM/8) uint8."""
    return np.packbits(v > 0, axis=-1, bitorder="little")


def pca_projekcija(v: np.ndarray, bitova: int, uzorak: int = 50_000, seed: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """(srednja vrednost (DIM,), komponente (bitova, DIM)) iz uzorka vektora."""
    rng = np.random.default_rng(seed)
    s = v[rng.choice(len(v), min(uzorak, len(v)), replace=False)].astype(np.float64)
    mu = s.mean(axis=0)
    _, _, wt = np.linalg.svd(s - mu, full_matrices=False)
    w = np.zeros((bitova, v.shape[1]), np.float64)
    w[:min(bitova, len(wt))] = wt[:bitova]  # (malo vektora: ostatak nule, bit uvek 0)
    return mu.astype(np.float32), w.astype(np.float32)


def binarno_proj(v: np.ndarray, mu: np.ndarray, w: np.ndarray) -> np.ndarray:
    """(n, DIM) float → (n, bitova/8) uint8: znak projekcije (v - mu) · w."""
    return np.packbits((v - mu) @ w.T > 0, axis=-1, bitorder="little")


def int8(v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    m = np.abs(v).max(axis=-1, keepdims=True)
    m[m == 0] = 1
    q = np.round(v / m * 127).astype(np.int8)
    return q, (m[:, 0] / 127).astype(np.float32)


_POPCOUNT = np.array([bin(i).count("1") for i in range(256)], np.uint8)


def pretrazi_kvantizovano(upit: np.ndarray, bitovi: np.ndarray, q8: np.ndarray, skale: np.ndarray,
                          k: int = 10, kandidata: int = KANDIDATA, maska: np.ndarray | None = None,
                          proj: tuple[np.ndarray, np.ndarray] | None = None,
                          bitovi_pun: np.ndarray | None = None) -> list[int]:
    """Ista logika kao Worker: Hamming nad binarnim vektorima, pa int8 preračunavanje.
    Sa `proj` su `bitovi` projekcija (prvi korak, KANDIDATA1), a `bitovi_pun` pun binarni vektor."""
    if proj is not None:
        ub = binarno_proj(upit[None, :], *proj)[0]
        h1 = _POPCOUNT[np.bitwise_xor(bitovi, ub)].sum(axis=1).astype(np.int32)
        if maska is not None:
            h1 = np.where(maska, h1, 10_000)
        n1 = min(KANDIDATA1, len(h1))
        k1 = np.argpartition(h1, n1 - 1)[:n1] if n1 < len(h1) else np.arange(len(h1))
        h2 = _POPCOUNT[np.bitwise_xor(bitovi_pun[k1], binarno(upit[None, :])[0])].sum(axis=1).astype(np.int32)
        hamming = np.full(len(bitovi), 10_000, np.int32)
        hamming[k1] = h2
    else:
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


# --------------------------------------------------------------------------- indeks za R2

R2_MAGIJA = b"SLVI"
R2_VERZIJA = 1


def r2_kljuc(otisak_korpusa: str, izgradjeno: str) -> str:
    """Ključ objekta u R2 bucket-u serbianlaw-vektori; novo izdanje = nov ključ (stari ostaju za povratak)."""
    return f"vektori/{otisak_korpusa[:16]}-{''.join(c for c in izgradjeno if c.isdigit())}.bin"


def r2_indeks(zaglavlje: dict, delovi: list[tuple[str, bytes]]) -> bytes:
    """Ceo indeks iz memorije Workera u jednom fajlu (čita ga `src/vektori.ts`, citajR2Indeks):

        "SLVI" | uint32 LE verzija | uint32 LE dužina JSON-a | JSON zaglavlje | delovi

    Zaglavlje nosi i `delovi: {ime: [pomeraj, dužina]}` (pomeraji od početka fajla, poravnati na 8 B,
    pa Worker pravi Float32Array / Uint32Array / Uint16Array direktno nad baferom, bez kopiranja).
    """
    def poravnaj(n: int) -> int:
        return (n + 7) // 8 * 8

    # dužina zaglavlja zavisi od pomeraja, a pomeraji od dužine zaglavlja: ponavlja se dok se ne ustali
    pocetak = 0
    while True:
        poz, mapa = pocetak, {}
        for ime, b in delovi:
            mapa[ime] = [poz, len(b)]
            poz = poravnaj(poz + len(b))
        js = json.dumps({**zaglavlje, "delovi": mapa}, ensure_ascii=False).encode("utf-8")
        novi = poravnaj(12 + len(js))
        if novi == pocetak:
            break
        pocetak = novi
    out = bytearray(R2_MAGIJA + struct.pack("<II", R2_VERZIJA, len(js)) + js)
    out += b" " * (pocetak - len(out))
    for ime, b in delovi:
        assert len(out) == mapa[ime][0]
        out += b
        out += b"\0" * (poravnaj(len(out)) - len(out))
    return bytes(out)
