"""Otisak korpusa: SHA-256 nad (id, tekst) svih stavova za embedding, redom.

Isti otisak upisuju `izgradi_indeks.py` (tabela `meta`), `vektori_lokalno.py`
(tabela `vektori_meta`) i `sajt/izgradi.py` (`dist/izdanje.json`), pa se lako
proveri da sajt, tekst u D1 i vektori potiču iz istog izdanja korpusa
(`skripte/objavi.py`, `/api/v1/stanje`).
"""
from __future__ import annotations

import hashlib
from typing import Iterable


def otisak_stavova(stavovi: Iterable[dict]) -> str:
    h = hashlib.sha256()
    for s in stavovi:
        h.update(s["id"].encode("utf-8") + b"\0" + s["tekst"].encode("utf-8") + b"\n")
    return h.hexdigest()
