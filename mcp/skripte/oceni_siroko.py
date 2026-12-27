#!/usr/bin/env python3
"""Gde se gubi tačna odredba: ocena semantičke pretrage nad celim korpusom.

Za svako pitanje iz test/siri_upiti.json razdvaja tri moguća gubitka:
  model        rang očekivane odredbe u tačnoj pretrazi (float32, svi stavovi)
  prvi korak   da li je odredba među kandidatima PCA projekcije i punog binarnog vektora (kao u Workeru)
  rangiranje   šta bi promenili prednost zakona i poseban vektor za svaku tačku stava

Čita proizvode izgradnje (build/): stavovi.jsonl, vektori_f32.npy, vektori_indeks.bin, korpus.sqlite.
Vektori se čitaju deo po deo, pa je dovoljno oko 2 GB memorije.

Sa --redjanje MODEL meri i drugi korak: model koji čita pitanje i stav zajedno i ponovo ređa prve kandidate.

  python skripte/oceni_siroko.py [--bez-tacaka] [--redjanje BAAI/bge-reranker-base] [--izlaz rezultat.json]
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import struct
import sys
from pathlib import Path

import numpy as np

MCP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(MCP / "skripte"))
from normalizacija import normalizuj  # noqa: E402
from vektori_zajednicko import DIM, Model, binarno, binarno_proj, int8  # noqa: E402

BUILD = MCP / "build"
DEO = 50_000
TOP = 500
_POP = np.array([bin(i).count("1") for i in range(256)], np.uint8)


def prosiri(upit: str) -> str:
    """Upit sa zamenskim izrazima, kao u Workeru (pretrazi → sinonimiUpita)."""
    grupe = json.loads((MCP / "podaci" / "sinonimi.json").read_text(encoding="utf-8"))["grupe"]
    reci = normalizuj(upit).split(" ")
    izrazi = [i for g in grupe if any(r.startswith(k) for r in reci for k in g["koreni"]) for i in g["izrazi"]]
    return f"{upit} ({'; '.join(izrazi)})" if izrazi else upit


def citaj_indeks(putanja: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    b = np.memmap(putanja, np.uint8, "r")
    _, duzina = struct.unpack("<II", b[4:12].tobytes())
    z = json.loads(b[12:12 + duzina].tobytes())
    def deo(ime: str, tip: str) -> np.ndarray:
        p, n = z["delovi"][ime]
        return np.frombuffer(b[p:p + n].tobytes(), tip)
    bajtova = z["proj_bitova"] // 8
    return deo("mu", "<f4"), deo("w", "<f4").reshape(-1, DIM), deo("bitovi", np.uint8).reshape(-1, bajtova)


def mera(rangovi: list[int]) -> str:
    n = len(rangovi)
    ima = lambda k: sum(1 for r in rangovi if 0 < r <= k)  # noqa: E731
    return f"prvi {ima(1):>3}  u 3 {ima(3):>3}  u 10 {ima(10):>3}  u 50 {ima(50):>3}  od {n}  MRR {sum(1 / r for r in rangovi if r) / n:.3f}"


def delovi_teksta(tekst: str, duzina: int = 1200) -> list[str]:
    """Dug stav na delove; svaki nosi naziv akta, član i uvodnu rečenicu, da model zna o čemu je reč."""
    if len(tekst) <= duzina:
        return [tekst]
    redovi = tekst.split("\n")
    uvod, deo, izlaz = redovi[0][:400], "", []
    for r in redovi[1:] or [tekst[400:]]:
        for i in range(0, len(r), duzina - 400):
            k = r[i:i + duzina - 400]
            if deo and len(deo) + len(k) > duzina - 400:
                izlaz.append(f"{uvod}\n{deo}"); deo = ""
            deo += ("\n" if deo else "") + k
    return (izlaz + [f"{uvod}\n{deo}"])[:8]


def redjanje(a, upiti, prosireno, zakon, tekst_od, ispis, rang) -> None:
    import time
    from sentence_transformers import CrossEncoder
    m = CrossEncoder(a.redjanje, max_length=512, device=a.uredjaj)
    print(f"\n5. PONOVNO REĐANJE: {a.redjanje}", flush=True)
    osnova = []
    for i, s in prosireno:
        s = s + 0.02 * zakon[i]
        r = np.argsort(-s, kind="stable")[:50]
        osnova.append((i[r], s[r]))
    ispis("  polazni redosled (5000 → 300, prednost zakona +0.02)", [rang(i, u) for (i, _), u in zip(osnova, upiti)])
    pocetak, celo = [], []
    t0, parova = time.time(), 0
    with (BUILD / "stavovi.jsonl").open("rb") as f:
        for (i, _), u in zip(osnova, upiti):
            parovi, cije = [], []
            for j, x in enumerate(i):
                f.seek(tekst_od[int(x)])
                for d in delovi_teksta(json.loads(f.readline())["tekst"]):
                    parovi.append((u["upit"], d)); cije.append(j)
            o = np.asarray(m.predict(parovi, batch_size=16, show_progress_bar=False), np.float32).reshape(-1)  # sigmoid
            parova += len(parovi)
            cije = np.array(cije)
            pocetak.append(np.array([o[cije == j][0] for j in range(len(i))]))
            celo.append(np.array([o[cije == j].max() for j in range(len(i))]))
    print(f"  parova {parova}, {parova / len(upiti):.0f} po pitanju, {time.time() - t0:.0f} s", flush=True)
    for ime, ocene in (("prvi deo stava", pocetak), ("najbolji deo stava", celo)):
        for n in (20, 50):
            def novi(skor) -> list[int]:
                izl = []
                for (i, s), o, u in zip(osnova, ocene, upiti):
                    k = skor(s[:n], o[:n])
                    izl.append(rang(np.concatenate([i[:n][np.argsort(-k, kind="stable")], i[n:]]), u))
                return izl
            mesta = lambda x: np.argsort(np.argsort(-x, kind="stable"))  # noqa: E731
            ispis(f"  {ime}, prvih {n}: samo model za ređanje", novi(lambda s, o: o))
            for t in (0.5, 1.0, 2.0):
                ispis(f"  {ime}, prvih {n}: spoj rangova, težina ređanja {t:g}",
                      novi(lambda s, o: 1 / (10 + mesta(s)) + t / (10 + mesta(o))), po_grupi=t == 1.0)
            for t in (0.05, 0.1, 0.2):
                ispis(f"  {ime}, prvih {n}: kosinus + {t:g} × ocena", novi(lambda s, o: s + t * o), po_grupi=t == 0.1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--uredjaj", default=None)
    ap.add_argument("--nasumicnih", type=int, default=100, help="nasumični stavovi kao upiti, za odziv prvog koraka")
    ap.add_argument("--bez-tacaka", action="store_true")
    ap.add_argument("--redjanje", help="model koji ponovo ređa kandidate, npr. BAAI/bge-reranker-base")
    ap.add_argument("--izlaz", type=Path, default=BUILD / "ocena_siroko.json")
    a = ap.parse_args()

    ids, akti, tekst_od = [], [], []
    with (BUILD / "stavovi.jsonl").open("rb") as f:
        while True:
            poz = f.tell()
            l = f.readline()
            if not l:
                break
            s = json.loads(l)
            ids.append(s["odredba_id"]); akti.append(s["akt"]); tekst_od.append(poz)
    mesto = {x: i for i, x in enumerate(ids)}
    zakoni = {json.loads(p.read_text(encoding="utf-8"))["id"]
              for v in ("zakoni", "ustav") for p in (MCP.parent / "propisi" / v).glob("**/meta.json")}
    zakon = np.array([x in zakoni for x in akti])
    V = np.load(BUILD / "vektori_f32.npy", mmap_mode="r")
    assert len(V) == len(ids), "vektori_f32.npy ne odgovara stavovi.jsonl"
    upiti = json.loads((MCP / "test" / "siri_upiti.json").read_text(encoding="utf-8"))["upiti"]
    upiti += [{"grupa": "IZ", **u} for u in json.loads((MCP / "test" / "zlatni_upiti.json").read_text(encoding="utf-8"))["upiti"]]
    for u in upiti:
        u["mesta"] = [mesto[x] for x in u["ocekivano"] if x in mesto]
        if not u["mesta"]:
            print("nema u izgradnji:", u["ocekivano"], file=sys.stderr)
    upiti = [u for u in upiti if u["mesta"]]
    print(f"stavova {len(ids)} (zakoni {int(zakon.sum())}), pitanja {len(upiti)}", flush=True)

    model = Model(uredjaj=a.uredjaj)
    QV = model.ugradi([prosiri(u["upit"]) for u in upiti])
    nas = np.sort(np.random.default_rng(1).choice(len(V), a.nasumicnih, replace=False))
    Q = np.concatenate([QV, np.asarray(V[nas])])

    # --- tačna pretraga: ceo V jednom, u delovima
    top_i = np.zeros((len(Q), 0), np.int64)
    top_s = np.zeros((len(Q), 0), np.float32)
    for p in range(0, len(V), DEO):
        S = Q @ np.asarray(V[p:p + DEO]).T
        for k, m in enumerate(nas):
            if p <= m < p + DEO:
                S[len(QV) + k, m - p] = -9  # nasumični stav ne traži samog sebe
        n = min(TOP, S.shape[1])
        i = np.argpartition(-S, n - 1, axis=1)[:, :n]
        top_i = np.concatenate([top_i, i + p], axis=1)
        top_s = np.concatenate([top_s, np.take_along_axis(S, i, 1)], axis=1)
        r = np.argsort(-top_s, axis=1, kind="stable")[:, :TOP]
        top_i, top_s = np.take_along_axis(top_i, r, 1), np.take_along_axis(top_s, r, 1)

    def rang(lista, u) -> int:
        poz = [k for k, x in enumerate(lista, 1) if x in u["mesta"]]
        return poz[0] if poz else 0

    grupe = sorted({u["grupa"] for u in upiti})
    def ispis(ime: str, rangovi: list[int], po_grupi: bool = True) -> None:
        print(f"\n{ime}\n  sve {mera(rangovi)}")
        for g in grupe if po_grupi else []:
            print(f"  {g}  {mera([r for r, u in zip(rangovi, upiti) if u['grupa'] == g])}")
        sys.stdout.flush()

    tacno = [rang(top_i[q], u) for q, u in enumerate(upiti)]
    ispis("1. MODEL: tačna pretraga (rang 0 = nije u prvih 500)", tacno)

    # --- prvi korak, kao Worker
    mu, W, B = citaj_indeks(BUILD / "vektori_indeks.bin")
    B64 = np.ascontiguousarray(B).view(np.uint64)
    qb = np.ascontiguousarray(binarno_proj(Q, mu, W)).view(np.uint64)
    varijante = [(2000, 300), (2000, 1000), (5000, 300), (5000, 1000), (10000, 1000), (20000, 1000)]
    odziv = {v: [] for v in varijante}
    lista10 = {v: [] for v in varijante}
    rang1 = []
    prosireno: list[tuple[np.ndarray, np.ndarray]] = []  # po pitanju: 300 kandidata iz 5.000 i njihov int8 skor
    for q in range(len(Q)):
        h = np.bitwise_count(B64 ^ qb[q]).sum(axis=1).astype(np.int32) if hasattr(np, "bitwise_count") \
            else _POP[B ^ binarno_proj(Q[q:q + 1], mu, W)[0]].sum(axis=1, dtype=np.int32)
        if q < len(QV):
            m = min(upiti[q]["mesta"], key=lambda x: h[x])
            rang1.append(int((h < h[m]).sum()) + 1)
        else:
            h[nas[q - len(QV)]] = 9999
        n = min(20000, len(h))
        svi = np.argpartition(h, n - 1)[:n]
        svi = svi[np.argsort(h[svi], kind="stable")]
        Vk = np.asarray(V[np.sort(svi)])
        red = np.argsort(np.argsort(svi))  # mesto kandidata u Vk
        h2 = _POP[binarno(Vk) ^ binarno(Q[q:q + 1])[0]].sum(axis=1, dtype=np.int32)
        q8, sk = int8(Vk)
        s = (q8.astype(np.float32) @ Q[q]) * sk
        for n1, n2 in varijante:
            k1 = red[:n1]
            k2 = k1[np.argsort(h2[k1], kind="stable")[:n2]]
            k3 = k2[np.argsort(-s[k2])[:50]]
            rez = np.sort(svi)[k3].tolist()
            if (n1, n2) == (5000, 300) and q < len(QV):
                prosireno.append((np.sort(svi)[k2], s[k2]))
            odziv[(n1, n2)].append(len(set(rez[:10]) & set(top_i[q][:10].tolist())) / 10)
            lista10[(n1, n2)].append(rez)
    print("\n2. PRVI KORAK: koliko od tačnih prvih 10 ostaje posle sužavanja (pitanja / nasumični stavovi)")
    for v in varijante:
        o = odziv[v]
        print(f"  {v[0]:>5} → {v[1]:>4}: {np.mean(o[:len(QV)]):.3f} / {np.mean(o[len(QV):]):.3f}   "
              + mera([rang(l, u) for l, u in zip(lista10[v], upiti)]))
    izgubljeno = [(u["upit"], t, r) for u, t, r, l in zip(upiti, tacno, rang1, lista10[(2000, 300)]) if 0 < t <= 50 and not rang(l, u)]
    print(f"  tačna pretraga nalazi u prvih 50, a Worker ne: {len(izgubljeno)}", *izgubljeno, sep="\n    ", flush=True)

    # --- prednost zakona
    print("\n3. PODZAKONSKI AKTI ISPRED ZAKONA")
    for g in ("ZK", "ZL", "IZ"):
        udeo = [float(np.mean(~zakon[top_i[q][:10]])) for q, u in enumerate(upiti) if u["grupa"] == g]
        print(f"  {g}: udeo podzakonskih u prvih 10: {np.mean(udeo):.2f}")
    samo_zakoni = [rang(top_i[q][zakon[top_i[q]]], u) if u["grupa"] in ("ZK", "ZL", "IZ") else tacno[q] for q, u in enumerate(upiti)]
    ispis("  kad bi se kod pitanja o zakonu gledali samo zakoni (gornja granica)", samo_zakoni)
    for d in (0.01, 0.02, 0.03, 0.05):
        ispis(f"  prednost zakona +{d:g} na kosinus",
              [rang(top_i[q][np.argsort(-(top_s[q] + d * zakon[top_i[q]]), kind="stable")], u) for q, u in enumerate(upiti)])

    # --- poseban vektor za svaku tačku, za prvih 100 kandidata
    if not a.bez_tacaka:
        db = sqlite3.connect(f"file:{(BUILD / 'korpus.sqlite').as_posix()}?mode=ro", uri=True)
        kand = sorted({int(x) for q in range(len(QV)) for x in top_i[q][:100]})
        tekstovi, cije = [], []
        with (BUILD / "stavovi.jsonl").open("rb") as f:
            for x in kand:
                red = db.execute("SELECT akt_id, rb FROM odredbe WHERE id = ?", (ids[x],)).fetchone()
                if not red:
                    continue
                f.seek(tekst_od[x])
                uvod = json.loads(f.readline())["tekst"].split("\n")[0][:400]
                # tačke su odmah iza svog stava (rb raste)
                for tid, t, nivo in db.execute("SELECT id, tekst, nivo FROM odredbe WHERE rb > ? AND rb <= ? ORDER BY rb", (red[1], red[1] + 200)):
                    if nivo != "tacka" or not tid.startswith(ids[x] + "/"):
                        break
                    tekstovi.append(f"{uvod} {re.sub(r'^[0-9a-z]+[).] *', '', t)}"[:1500]); cije.append(x)
        print(f"\n4. POSEBAN VEKTOR ZA TAČKU: {len(tekstovi)} tačaka u {len(set(cije))} stavova-kandidata", flush=True)
        TV = model.ugradi(tekstovi)
        cije = np.array(cije)
        St = QV @ TV.T
        for d in (0.0, 0.02):
            rangovi = []
            for q, u in enumerate(upiti):
                k = top_i[q][:100]
                s = top_s[q][:100] + 0
                for j, x in enumerate(k):
                    m = St[q][cije == x]
                    if len(m):
                        s[j] = max(s[j], m.max())
                rangovi.append(rang(k[np.argsort(-(s + d * zakon[k]), kind="stable")], u))
            ispis(f"  najbolji od vektora stava i tačaka, prednost zakona +{d:g}", rangovi)

    if a.redjanje:
        redjanje(a, upiti, prosireno, zakon, tekst_od, ispis, rang)

    a.izlaz.write_text(json.dumps([{**{k: v for k, v in u.items() if k != "mesta"}, "tacno": tacno[q], "rang_projekcije": rang1[q],
                                    "prvih": [[ids[x], round(float(s), 4)] for x, s in zip(top_i[q][:50], top_s[q][:50])]}
                                   for q, u in enumerate(upiti)], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
