"""Normalizacija teksta za pretragu: ćirilica → latinica, mala slova, bez dijakritika.

Ista pravila implementira `src/normalizacija.ts`; oba prolaze iste test
primere iz `test/normalizacija.json`.
"""
from __future__ import annotations

import re
import unicodedata

CIR_LAT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "ђ": "đ", "е": "e", "ж": "ž",
    "з": "z", "и": "i", "ј": "j", "к": "k", "л": "l", "љ": "lj", "м": "m", "н": "n",
    "њ": "nj", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "ћ": "ć", "у": "u",
    "ф": "f", "х": "h", "ц": "c", "ч": "č", "џ": "dž", "ш": "š",
}
# Posle prevođenja u latinicu: đ → dj (uobičajeno pisanje bez dijakritika),
# ostali znaci gube dijakritiku (č, ć → c; š → s; ž → z).
BEZ_DIJAKRITIKA = {"đ": "dj", "č": "c", "ć": "c", "š": "s", "ž": "z"}

_NE_SLOVO = re.compile(r"[^0-9a-z]+")


def u_latinicu(tekst: str) -> str:
    return "".join(CIR_LAT.get(ch, ch) for ch in tekst.lower())


def normalizuj(tekst: str) -> str:
    """Tekst za FTS indeks i upite: latinica, mala slova, bez dijakritika,
    interpunkcija → razmak."""
    s = u_latinicu(unicodedata.normalize("NFC", tekst))
    s = "".join(BEZ_DIJAKRITIKA.get(ch, ch) for ch in s)
    # Ostale dijakritike (npr. strana imena) uklanjamo razlaganjem.
    s = "".join(c for c in unicodedata.normalize("NFD", s) if not unicodedata.combining(c))
    return " ".join(_NE_SLOVO.sub(" ", s).split())
