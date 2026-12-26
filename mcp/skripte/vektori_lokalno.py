#!/usr/bin/env python3
"""Vektori stavova lokalno (bge-m3 na laptopu) → D1 tabele za pretragu bez Vectorize-a.

Ulaz:  mcp/build/stavovi.jsonl (iz izgradi_indeks.py)
Izlaz: mcp/build/vektori.sql          tabele vektori, vektori_blokovi, vektori_meta (D1 serbianlaw-korpus)
       mcp/build/vektori_indeks.bin   indeks iz memorije Workera u jednom fajlu, za R2 (serbianlaw-vektori);
                                      ključ je u vektori_meta.r2_kljuc i vektori_statistika.json
       mcp/build/vektori.sqlite       iste tabele lokalno (iz njih objavi.py pravi izmene, skripte/izmene.py)
       mcp/build/vektori_f32.npy      puni float32 vektori (za ocenu i Vectorize); sa --lazni se briše na kraju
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
from izmene import OPSEG, VEKTORI, Otisci, baze_akata, naredbe_ins, otisak_seme  # noqa: E402
from otisak import otisak_stavova  # noqa: E402
from vektori_zajednicko import BLOK, DIM, MODEL, PROJ_BITOVA, Model, binarno, binarno_proj, int8, pca_projekcija, r2_indeks, r2_kljuc  # noqa: E402

BUILD = MCP / "build"
# 4: vektori.ord je stabilan po aktu (akti_baze); mora odgovarati FORMAT u src/vektori.ts. Ulazi i u otisak
# akata: povećati ga i kad se promeni kvantizacija, da se vektori ponovo upišu.
FORMAT = "4"
DEO = 16_384  # stavova po koraku: puni vektori (4,5 GB za 1,1 milion stavova) su na disku, ne u memoriji

SEMA = """
DROP TABLE IF EXISTS vektori;
DROP TABLE IF EXISTS vektori_blokovi;
DROP TABLE IF EXISTS vektori_meta;
DROP TABLE IF EXISTS vektori_projekcija;
DROP TABLE IF EXISTS otisci_vektora;
-- po stavu: pun binarni vektor (128 B, drugi korak) i int8 vektor (preračunavanje);
-- ord = početak opsega akta (vektori_meta.akti_baze) + redni broj stava u aktu, pa se ne menja kad se menjaju drugi akti
CREATE TABLE vektori (ord INTEGER PRIMARY KEY, odredba_id TEXT NOT NULL, skala REAL NOT NULL, bitovi BLOB, int8 BLOB NOT NULL);
-- indeks u memoriji Workera: projektovani binarni vektori (proj_bitova/8 B) u blokovima od {blok};
-- akti: uint16 (LE) indeks akta po vektoru
CREATE TABLE vektori_blokovi (blok INTEGER PRIMARY KEY, od_ord INTEGER NOT NULL, broj INTEGER NOT NULL, bitovi BLOB NOT NULL, akti BLOB NOT NULL);
CREATE TABLE vektori_meta (kljuc TEXT PRIMARY KEY, vrednost TEXT);
-- PCA projekcija: red -1 = srednja vrednost, red i = komponenta i (float32 LE, DIM vrednosti)
CREATE TABLE vektori_projekcija (red INTEGER PRIMARY KEY, w BLOB NOT NULL);
-- otisak vektora po aktu: sledeća objava upisuje samo izmenjene akte (skripte/izmene.py)
CREATE TABLE otisci_vektora (akt_id TEXT PRIMARY KEY, baza INTEGER NOT NULL, otisci TEXT NOT NULL) WITHOUT ROWID;
""".format(blok=BLOK)


def popuni_vektore(V: np.ndarray, stavovi: list[dict], hesevi: list[str], model: Model, serija: int) -> int:
    """Upisuje u V vektore iz keša, a ostale računa (isti tekst jednom); vraća broj izračunatih."""
    mesta: dict[str, list[int]] = {}
    for i, h in enumerate(hesevi):
        mesta.setdefault(h, []).append(i)
    # test vektori se računaju brže nego što se čitaju iz keša, pa im keš ne treba
    kes = None if model.lazni else sqlite3.connect(BUILD / "vektori_kes.sqlite")
    nova = list(mesta)
    if kes:
        kes.execute("CREATE TABLE IF NOT EXISTS kes (h TEXT PRIMARY KEY, v BLOB NOT NULL)")
        poznato = set()
        for i in range(0, len(nova), 500):
            deo = nova[i:i + 500]
            for h, v in kes.execute(f"SELECT h, v FROM kes WHERE h IN ({','.join('?' * len(deo))})", deo):
                V[mesta[h]] = np.frombuffer(v, np.float32)
                poznato.add(h)
        nova = [h for h in nova if h not in poznato]
    print(f"Stavova: {len(stavovi)}, različitih tekstova: {len(mesta)}, iz keša: {len(mesta) - len(nova)}, "
          f"računa se: {len(nova)} ({model.ime})", file=sys.stderr)
    for i in range(0, len(nova), 1024):
        deo = nova[i:i + 1024]
        v = model.ugradi([stavovi[mesta[h][0]]["tekst"] for h in deo], serija)
        assert v.shape[1] == DIM, f"očekivano {DIM} dimenzija, a model daje {v.shape[1]}"
        if kes:
            kes.executemany("INSERT OR REPLACE INTO kes VALUES (?, ?)", [(h, v[k].tobytes()) for k, h in enumerate(deo)])
            kes.commit()
        for k, h in enumerate(deo):
            V[mesta[h]] = v[k]
    if kes:
        kes.close()
    return len(nova)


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

    with (BUILD / "stavovi.jsonl").open(encoding="utf-8") as f:
        stavovi = [json.loads(l) for l in f if l.strip()]
    model = Model(args.model, args.uredjaj, args.lazni, args.fp16)

    # --- keš po (model, tekst); puni vektori idu pravo u fajl na disku
    hesevi = [hashlib.sha256((model.ime + "\0" + s["tekst"]).encode()).hexdigest() for s in stavovi]
    f32 = BUILD / "vektori_f32.npy"
    V = np.lib.format.open_memmap(f32, mode="w+", dtype=np.float32, shape=(len(stavovi), DIM))
    t0 = time.time()
    izracunato = popuni_vektore(V, stavovi, hesevi, model, args.serija)
    trajanje = time.time() - t0
    V.flush()

    # --- kvantizacija i SQL
    akti = sorted({s["akt"] for s in stavovi})
    if len(akti) > 65535:
        raise SystemExit("akt indeks je uint16 (najviše 65.535 akata)")
    po_aktu = {a: i for i, a in enumerate(akti)}
    baze = baze_akata(akti)
    # ord u tabeli vektori: početak opsega akta + redni broj stava u aktu. Worker ga računa iz mesta u indeksu,
    # pa stavovi jednog akta moraju biti jedan za drugim.
    ordovi, u_aktu = [], {}
    for i, s in enumerate(stavovi):
        a = s["akt"]
        if a in u_aktu and stavovi[i - 1]["akt"] != a:
            raise SystemExit(f"{a}: stavovi akta nisu uzastopni u stavovi.jsonl")
        n = u_aktu[a] = u_aktu.get(a, -1) + 1
        if n >= OPSEG:
            raise SystemExit(f"{a}: više od {OPSEG} stavova, opseg rednih brojeva (izmene.OPSEG) je mali")
        ordovi.append(baze[a] + n)
    akt_idx = np.array([po_aktu[s["akt"]] for s in stavovi], "<u2")  # uint16, little-endian (Uint16Array u Workeru)
    delovi_v = [slice(i, i + DEO) for i in range(0, len(V), DEO)]
    B = np.concatenate([binarno(V[d]) for d in delovi_v])
    if args.proj_bitova:
        if args.proj_bitova % 32:
            raise SystemExit("--proj-bitova mora biti deljivo sa 32")
        mu, W = pca_projekcija(V, args.proj_bitova)
        Bm = np.concatenate([binarno_proj(V[d], mu, W) for d in delovi_v])  # u memoriji Workera
    else:
        Bm = B

    izgradjeno = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    otisak = otisak_stavova(stavovi)
    kljuc = r2_kljuc(otisak, izgradjeno)
    # isti indeks (projekcija, binarni vektori, akti) u jednom fajlu za R2: Worker ga čita jednim
    # GET-om umesto ~80 upita u D1; tabele vektori_blokovi i vektori_projekcija ostaju kao rezerva
    zaglavlje = {"format": FORMAT, "izgradjeno": izgradjeno, "otisak_korpusa": otisak, "broj": len(stavovi),
                 "dim": DIM, "proj_bitova": args.proj_bitova}
    delovi = [("bitovi", Bm.tobytes()), ("akti", akt_idx.tobytes())]
    if args.proj_bitova:
        delovi = [("mu", mu.astype("<f4").tobytes()), ("w", W.astype("<f4").tobytes())] + delovi
    (BUILD / "vektori_indeks.bin").write_bytes(r2_indeks(zaglavlje, delovi))

    meta = {
        "format": FORMAT,
        "proj_bitova": str(args.proj_bitova),
        "model": model.ime, "workers_ai_model": "@cf/baai/bge-m3" if not args.lazni else None,
        "dim": str(DIM), "broj": str(len(stavovi)), "blok": str(BLOK), "akti": json.dumps(akti),
        "akti_baze": json.dumps([baze[a] for a in akti]),
        "otisak_seme": otisak_seme(SEMA),
        "izgradjeno": izgradjeno,
        # mora biti jednak meta.otisak_korpusa iz izgradi_indeks.py (isto izdanje korpusa)
        "otisak_korpusa": otisak,
        # objekat u R2 (objavi.py ga šalje pre punjenja D1); bez njega Worker čita blokove iz D1
        "r2_kljuc": kljuc,
    }
    meta = podeli_meta(podeli_meta(meta, "akti"), "akti_baze")

    otisci = Otisci()
    for s, o, h in zip(stavovi, ordovi, hesevi):
        # otisak ulaza (model, tekst, format), ne samih brojeva: ponovo izračunat vektor istog teksta
        # može da se razlikuje u poslednjoj decimali, a to nije razlog za nov upis
        otisci.dodaj(s["akt"], "vektori", [o, s["odredba_id"], h, FORMAT, args.proj_bitova])
    blokovi = ((b, b * BLOK, min(BLOK, len(stavovi) - b * BLOK), Bm[b * BLOK:(b + 1) * BLOK].tobytes(),
                akt_idx[b * BLOK:(b + 1) * BLOK].tobytes()) for b in range((len(stavovi) + BLOK - 1) // BLOK))
    projekcija = ([(-1, mu.astype("<f4").tobytes())] + [(i, W[i].astype("<f4").tobytes()) for i in range(len(W))]
                  if args.proj_bitova else [])
    tabele = [
        ("vektori", ["ord", "odredba_id", "skala", "bitovi", "int8"], VEKTORI.po,
         ((ordovi[i], stavovi[i]["odredba_id"], float(skala), B[i].tobytes() if args.proj_bitova else None, q.tobytes())
          for d in delovi_v for i, (q, skala) in enumerate(zip(*int8(V[d])), d.start))),
        ("vektori_projekcija", ["red", "w"], 5, projekcija),
        ("vektori_blokovi", ["blok", "od_ord", "broj", "bitovi", "akti"], 1, blokovi),
        ("otisci_vektora", ["akt_id", "baza", "otisci"], 50, otisci.redovi(baze)),
        ("vektori_meta", ["kljuc", "vrednost"], 50, meta.items()),
    ]
    db_putanja = BUILD / "vektori.sqlite"
    db_putanja.unlink(missing_ok=True)
    db = sqlite3.connect(db_putanja)
    db.executescript(SEMA)
    for tabela, kolone, _, redovi in tabele:
        db.executemany(f"INSERT INTO {tabela} VALUES ({','.join('?' * len(kolone))})", redovi)
    db.commit()
    with (BUILD / "vektori.sql").open("w", encoding="utf-8", newline="\n") as f:
        f.write(SEMA + "\n")
        for tabela, kolone, po, _ in tabele:  # red po red, bez celog fajla (1,6 GB) u memoriji
            for naredba in naredbe_ins(tabela, kolone, db.execute(f"SELECT * FROM {tabela}"), po):
                f.write(naredba + "\n")
    db.close()

    if args.vectorize:
        with (BUILD / "vektori.ndjson").open("w", encoding="utf-8", newline="\n") as f:
            for s, v in zip(stavovi, V):
                f.write(json.dumps({"id": s["id"], "values": [round(float(x), 6) for x in v],
                                    "metadata": {"akt": s["akt"], "clan": s["clan"]}}) + "\n")

    stat = {
        "model": model.ime, "otisak_korpusa": otisak_stavova(stavovi), "vektora": len(stavovi), "izracunato_sada": izracunato,
        "sekundi": round(trajanje, 1), "stavova_u_sekundi": round(izracunato / trajanje, 1) if izracunato and trajanje else None,
        "binarno_bajtova": int(B.nbytes), "u_memoriji_bajtova": int(Bm.nbytes), "int8_bajtova": len(stavovi) * DIM, "sql_bajtova": (BUILD / "vektori.sql").stat().st_size,
        "r2_kljuc": kljuc, "r2_bajtova": (BUILD / "vektori_indeks.bin").stat().st_size,
    }
    (BUILD / "vektori_statistika.json").write_text(json.dumps(stat, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(stat, indent=1))
    if args.lazni:
        V._mmap.close()  # Windows ne briše fajl dok je mapiran, a generatori iznad još drže V
        del V
        f32.unlink()
    return 0


if __name__ == "__main__":
    sys.exit(main())
