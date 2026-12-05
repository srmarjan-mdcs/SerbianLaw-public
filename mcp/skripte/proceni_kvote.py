#!/usr/bin/env python3
"""Procena da li korpus staje u kvote Workers Paid plana (iz build/statistika.json).

Cene i uključene kvote (Cloudflare dokumentacija, provereno 5. 12. 2026):
  D1:        5 GB skladišta uključeno, zatim $0,75/GB-mes; 25 mlrd. pročitanih i 50 M upisanih redova mesečno
  Vectorize: 10 M uskladištenih dimenzija (zatim $0,05/100 M) i 50 M upitnih dimenzija mesečno (zatim $0,01/M);
             upitne dimenzije = (broj upita + broj uskladištenih vektora) × dimenzija, mesečno
  Workers AI: 10.000 neurona dnevno besplatno, zatim $0,011/1.000; bge-m3 ≈ 1.075 neurona / M ulaznih tokena
  Workers:   10 M zahteva mesečno uključeno (deli ceo nalog), zatim $0,30/M
"""
import json
import sys
from pathlib import Path

st = json.loads((Path(__file__).resolve().parent.parent / "build" / "statistika.json").read_text())
B_PO_STAVU = st["d1_bajtova"] / st["stavova"]
CLAN_PO_STAVU = st["clanova"] / st["stavova"]
TOKENA_PO_STAVU = st["znakova_za_embedding"] / st["stavova"] / 3.5  # gruba procena za srpsku latinicu
UPITA_MES = 30_000


def vectorize(vektora: float, dim: int) -> tuple[float, float, float]:
    skl = vektora * dim
    upit = (vektora + UPITA_MES) * dim
    cena = max(0, skl - 10e6) * 0.05 / 100e6 + max(0, upit - 50e6) * 0.01 / 1e6
    return skl, upit, cena


def red(naziv: str, stavova: float) -> None:
    d1_gb = stavova * B_PO_STAVU / 1e9
    print(f"\n## {naziv}: ~{stavova:,.0f} stavova, D1 ≈ {d1_gb:.2f} GB "
          f"({'u kvoti' if d1_gb <= 5 else f'${(d1_gb - 5) * 0.75:.2f}/mes'})")
    for opis, vek, dim in [
        ("po stavu, bge-m3 (1024)", stavova, 1024),
        ("po članu, bge-m3 (1024)", stavova * CLAN_PO_STAVU, 1024),
        ("po članu, embeddinggemma (768)", stavova * CLAN_PO_STAVU, 768),
    ]:
        skl, upit, cena = vectorize(vek, dim)
        print(f"  Vectorize {opis:32s} vektora {vek:>10,.0f}  uskl. {skl / 1e6:8.1f} M  upitne {upit / 1e6:8.1f} M/mes  → ${cena:.2f}/mes iznad kvote")
    vd1_gb = stavova * (1024 + 128 + 40) / 1e9
    mem_mb = stavova * 128 / 1e6
    print(f"  Vektori u D1 (int8 + binarno, sa laptopa): +{vd1_gb:.2f} GB D1 (ukupno {d1_gb + vd1_gb:.2f} GB"
          f"{', u kvoti' if d1_gb + vd1_gb <= 5 else ''}), binarni indeks u memoriji Workera {mem_mb:.0f} MB"
          f"{' (ne staje u 128 MB, deliti indeks)' if mem_mb > 100 else ''} → $0/mes")
    neurona = stavova * TOKENA_PO_STAVU / 1e6 * 1075
    print(f"  Embedding celog skupa (bge-m3): ~{neurona:,.0f} neurona jednokratno (${max(0, neurona - 10_000) * 0.011 / 1000:.2f} ako se uradi u jednom danu)")


print(f"Izmereno na pilotu: {st['stavova']} stavova, {st['clanova']} članova, D1 {st['d1_bajtova'] / 1e6:.2f} MB "
      f"({B_PO_STAVU:.0f} B/stav), ~{TOKENA_PO_STAVU:.0f} tokena/stav; pretpostavka {UPITA_MES:,} upita/mes.")
red("Pilot (izmereno)", st["stavova"])
red("Svi zakoni (1.865 × ~300 stavova, prosek pilot zakona)", 1865 * 300)
red("Ceo registar PIS (20.120 akata; podzakonski ~50 stavova)", 1865 * 300 + (20120 - 1865) * 50)
sys.exit(0)
