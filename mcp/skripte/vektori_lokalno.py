#!/usr/bin/env python3
"""Vektori stavova lokalno (bge-m3 na laptopu) → D1 tabele za pretragu bez Vectorize-a.

Ulaz:  mcp/build/stavovi.jsonl (iz izgradi_indeks.py)
Izlaz: mcp/build/vektori.sql          tabele vektori, vektori_blokovi, vektori_meta (D1 serbianlaw-korpus)
       mcp/build/vektori_indeks.bin   indeks iz memorije Workera u jednom fajlu, za R2 (serbianlaw-vektori);
                                      ključ je u vektori_meta.r2_kljuc i vektori_statistika.json
       mcp/build/vektori_f32.npy      puni float32 vektori (za ocenu i Vectorize)
       mcp/build/vektori_kes.sqlite   keš po hešu teksta: ponovna izgradnja računa samo izmenjene stavove
       mcp/build/vektori.ndjson       (opciono, --vectorize) za `wrangler vectorize upsert`

Instalacija (jednom):  pip install -r skripte/requirements-vektori.txt
Pokretanje:            python3 skripte/vektori_lokalno.py            (bge-m3, ~2,3 GB modela pri prvom pokretanju)
Bez modela (testovi):  python3 skripte/vektori_lokalno.py --lazni

Vektori iz BAAI/bge-m3 odgovaraju upitima koje Worker pravi istim modelom
na Workers AI (@cf/baai/bge-m3), pa se baza puni sa laptopa bez troška.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np

MCP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MCP / "skripte"))
from otisak import otisak_stavova  # noqa: E402
from vektori_zajednicko import BLOK, DIM, MODEL, PROJ_BITOVA, Model, binarno, binarno_proj, int8, pca_projekcija, r2_indeks, r2_kljuc  # noqa: E402

BUILD = MCP / "build"

SEMA = """
DROP TABLE IF EXISTS vektori;
DROP TABLE IF EXISTS vektori_blokovi;
DROP TABLE IF EXISTS vektori_meta;
DROP TABLE IF EXISTS vektori_projekcija;
-- po stavu: pun binarni vektor (128 B, drugi korak) i int8 vektor (preračunavanje); ord = redni broj u indeksu
CREATE TABLE vektori (ord INTEGER PRIMARY KEY, odredba_id TEXT NOT NULL, akt INTEGER NOT NULL, skala REAL NOT NULL, bitovi BLOB, int8 BLOB NOT NULL);
-- indeks u memoriji Workera: projektovani binarni vektori (proj_bitova/8 B) u blokovima od {blok};
-- akti: uint16 (LE) indeks akta po vektoru
CREATE TABLE vektori_blokovi (blok INTEGER PRIMARY KEY, od_ord INTEGER NOT NULL, broj INTEGER NOT NULL, bitovi BLOB NOT NULL, akti BLOB NOT NULL);
CREATE TABLE vektori_meta (kljuc TEXT PRIMARY KEY, vrednost TEXT);
-- PCA projekcija: red -1 = srednja vrednost, red i = komponenta i (float32 LE, DIM vrednosti)
CREATE TABLE vektori_projekcija (red INTEGER PRIMARY KEY, w BLOB NOT NULL);
""".format(blok=BLOK)


def sql_lit(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, (bytes, bytearray, memoryview)):
        return "X'" + bytes(v).hex() + "'"
    if isinstance(v, (int, float, np.integer, np.floating)):
        return repr(float(v)) if isinstance(v, (float, np.floating)) else str(int(v))
    return "'" + str(v).replace("'", "''") + "'"


MAX_NAREDBE = 90_000  # bajtova; D1 limit je 100 KB po SQL naredbi


def ins(tabela: str, kolone: list[str], redovi: list[tuple], po: int) -> list[str]:
    glava = f"INSERT INTO {tabela} ({','.join(kolone)}) VALUES\n"
    out, deo, vel = [], [], 0
    for r in redovi:
        t = "(" + ",".join(sql_lit(x) for x in r) + ")"
        n = len(t.encode("utf-8")) + 2
        if deo and (len(deo) >= po or vel + n > MAX_NAREDBE):
            out.append(glava + ",\n".join(deo) + ";")
            deo, vel = [], 0
        deo.append(t)
        vel += n
    if deo:
        out.append(glava + ",\n".join(deo) + ";")
    return out


def podeli_meta(meta: dict, kljuc: str, deo: int = 60_000) -> dict:
    """Vrednost dužu od jedne SQL naredbe deli na kljuc.0, kljuc.1, …; čitalac ih spaja po kljuc_delova."""
    v = meta[kljuc]
    if v is None or len(v.encode("utf-8")) <= deo:
        return meta
    delovi = [v[i:i + deo // 2] for i in range(0, len(v), deo // 2)]  # deo//2 znakova: i ćirilica staje
    meta = {k: x for k, x in meta.items() if k != kljuc}
    meta[f"{kljuc}_delova"] = str(len(delovi))
    meta.update({f"{kljuc}.{i}": d for i, d in enumerate(delovi)})
    return meta


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--lazni", action="store_true", help="deterministički test vektori, bez modela")
    ap.add_argument("--uredjaj", default=None, help="cpu | cuda | mps (podrazumevano: automatski)")
    ap.add_argument("--serija", type=int, default=32)
    ap.add_argument("--fp16", action="store_true", help="model u fp16 (brže na GPU-u)")
    ap.add_argument("--proj-bitova", type=int, default=PROJ_BITOVA,
                    help="bitova PCA projekcije u memoriji Workera (0 = pun binarni vektor, format bez projekcije)")
    ap.add_argument("--vectorize", action="store_true", help="napiši i build/vektori.ndjson za Vectorize")
    args = ap.parse_args()

    stavovi = [json.loads(l) for l in (BUILD / "stavovi.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    model = Model(args.model, args.uredjaj, args.lazni, args.fp16)

    # --- keš po (model, tekst)
    kes = sqlite3.connect(BUILD / "vektori_kes.sqlite")
    kes.execute("CREATE TABLE IF NOT EXISTS kes (h TEXT PRIMARY KEY, v BLOB NOT NULL)")
    hesevi = [hashlib.sha256((model.ime + "\0" + s["tekst"]).encode()).hexdigest() for s in stavovi]
    poznato = {}
    for i in range(0, len(hesevi), 500):
        deo = hesevi[i:i + 500]
        for h, v in kes.execute(f"SELECT h, v FROM kes WHERE h IN ({','.join('?' * len(deo))})", deo):
            poznato[h] = np.frombuffer(v, np.float32)
    nova = [i for i, h in enumerate(hesevi) if h not in poznato]
    print(f"Stavova: {len(stavovi)}, iz keša: {len(stavovi) - len(nova)}, računa se: {len(nova)} ({model.ime})", file=sys.stderr)

    t0 = time.time()
    for i in range(0, len(nova), 1024):
        deo = nova[i:i + 1024]
        v = model.ugradi([stavovi[j]["tekst"] for j in deo], args.serija)
        kes.executemany("INSERT OR REPLACE INTO kes VALUES (?, ?)", [(hesevi[j], v[k].tobytes()) for k, j in enumerate(deo)])
        kes.commit()
        for k, j in enumerate(deo):
            poznato[hesevi[j]] = v[k]
    trajanje = time.time() - t0
    kes.close()

    V = np.stack([poznato[h] for h in hesevi]).astype(np.float32)
    assert V.shape[1] == DIM, f"očekivano {DIM} dimenzija, a model daje {V.shape[1]}"
    np.save(BUILD / "vektori_f32.npy", V)

    # --- kvantizacija i SQL
    akti = sorted({s["akt"] for s in stavovi})
    if len(akti) > 65535:
        raise SystemExit("akt indeks je uint16 (najviše 65.535 akata)")
    po_aktu = {a: i for i, a in enumerate(akti)}
    akt_idx = np.array([po_aktu[s["akt"]] for s in stavovi], "<u2")  # uint16, little-endian (Uint16Array u Workeru)
    B = binarno(V)
    Q, S = int8(V)
    if args.proj_bitova:
        if args.proj_bitova % 32:
            raise SystemExit("--proj-bitova mora biti deljivo sa 32")
        mu, W = pca_projekcija(V, args.proj_bitova)
        Bm = binarno_proj(V, mu, W)  # u memoriji Workera
    else:
        Bm = B

    linije = [SEMA]
    linije += ins("vektori", ["ord", "odredba_id", "akt", "skala", "bitovi", "int8"],
                  [(i, s["odredba_id"], int(akt_idx[i]), float(S[i]), B[i].tobytes() if args.proj_bitova else None,
                    Q[i].tobytes()) for i, s in enumerate(stavovi)], 20)
    if args.proj_bitova:
        linije += ins("vektori_projekcija", ["red", "w"],
                      [(-1, mu.astype("<f4").tobytes())] + [(i, W[i].astype("<f4").tobytes()) for i in range(len(W))], 5)
    blokovi = [(b, b * BLOK, min(BLOK, len(stavovi) - b * BLOK), Bm[b * BLOK:(b + 1) * BLOK].tobytes(),
                akt_idx[b * BLOK:(b + 1) * BLOK].tobytes()) for b in range((len(stavovi) + BLOK - 1) // BLOK)]
    linije += ins("vektori_blokovi", ["blok", "od_ord", "broj", "bitovi", "akti"], blokovi, 1)
    izgradjeno = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    otisak = otisak_stavova(stavovi)
    kljuc = r2_kljuc(otisak, izgradjeno)
    # isti indeks (projekcija, binarni vektori, akti) u jednom fajlu za R2: Worker ga čita jednim
    # GET-om umesto ~80 upita u D1; tabele vektori_blokovi i vektori_projekcija ostaju kao rezerva
    zaglavlje = {"format": "3", "izgradjeno": izgradjeno, "otisak_korpusa": otisak, "broj": len(stavovi),
                 "dim": DIM, "proj_bitova": args.proj_bitova}
    delovi = [("bitovi", Bm.tobytes()), ("akti", akt_idx.tobytes())]
    if args.proj_bitova:
        delovi = [("mu", mu.astype("<f4").tobytes()), ("w", W.astype("<f4").tobytes())] + delovi
    (BUILD / "vektori_indeks.bin").write_bytes(r2_indeks(zaglavlje, delovi))

    meta = {
        "format": "3",  # 3: PCA projekcija (proj_bitova); mora odgovarati FORMAT u src/vektori.ts
        "proj_bitova": str(args.proj_bitova),
        "model": model.ime, "workers_ai_model": "@cf/baai/bge-m3" if not args.lazni else None,
        "dim": str(DIM), "broj": str(len(stavovi)), "blok": str(BLOK), "akti": json.dumps(akti),
        "izgradjeno": izgradjeno,
        # mora biti jednak meta.otisak_korpusa iz izgradi_indeks.py (isto izdanje korpusa)
        "otisak_korpusa": otisak,
        # objekat u R2 (objavi.py ga šalje pre punjenja D1); bez njega Worker čita blokove iz D1
        "r2_kljuc": kljuc,
    }
    meta = podeli_meta(meta, "akti")
    linije += ins("vektori_meta", ["kljuc", "vrednost"], list(meta.items()), 50)
    with (BUILD / "vektori.sql").open("w", encoding="utf-8", newline="\n") as f:
        for linija in linije:  # bez spajanja u jedan string od 1,6 GB
            f.write(linija + "\n")

    if args.vectorize:
        with (BUILD / "vektori.ndjson").open("w", encoding="utf-8", newline="\n") as f:
            for s, v in zip(stavovi, V):
                f.write(json.dumps({"id": s["id"], "values": [round(float(x), 6) for x in v],
                                    "metadata": {"akt": s["akt"], "clan": s["clan"]}}) + "\n")

    stat = {
        "model": model.ime, "otisak_korpusa": otisak_stavova(stavovi), "vektora": len(stavovi), "izracunato_sada": len(nova),
        "sekundi": round(trajanje, 1), "stavova_u_sekundi": round(len(nova) / trajanje, 1) if nova and trajanje else None,
        "binarno_bajtova": int(B.nbytes), "u_memoriji_bajtova": int(Bm.nbytes), "int8_bajtova": int(Q.nbytes), "sql_bajtova": (BUILD / "vektori.sql").stat().st_size,
        "r2_kljuc": kljuc, "r2_bajtova": (BUILD / "vektori_indeks.bin").stat().st_size,
    }
    (BUILD / "vektori_statistika.json").write_text(json.dumps(stat, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(stat, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
