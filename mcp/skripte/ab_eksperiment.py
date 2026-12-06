#!/usr/bin/env python3
"""A/B eksperiment efikasnosti SerbianLaw MCP servera preko `claude -p`.

Pokreće svako pitanje u praznom privremenom folderu, u novoj sesiji, sa
naizmeničnim redosledom varijanti (A = samo MCP, B = WebSearch/WebFetch bez MCP,
B0 = bez alata), beleži cenu ($), tokene, broj poteza i trajanje iz JSON izlaza
i pravi šifrovane odgovore (O01..ON) za slepo ocenjivanje.

Primeri:
  # Runda 2 (K1-K4), A vs B, 3 ponavljanja:
  python3 mcp/skripte/ab_eksperiment.py --runda 2 --varijante A,B --ponavljanja 3

  # Runda 1 (P1-P4), A vs B0, sa ličnim API ključem (bez 20/min anonimnog limita):
  python3 mcp/skripte/ab_eksperiment.py --runda 1 --varijante A,B0 --api-kljuc slk_...

  # Brza proba (1 ponavljanje, bez pozivanja Claude-a):
  python3 mcp/skripte/ab_eksperiment.py --runda 2 --ponavljanja 1 --suvo
"""
from __future__ import annotations

import argparse
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

PODRAZUMEVANI_MCP = "https://serbianlaw-mcp.gmsrki.workers.dev/mcp"

RUNDA_1 = [
    ("P1", "Ko prema Ustavu Republike Srbije ima pravo da bira i da bude biran? Navedi tačan citat i da li odredba trenutno važi."),
    ("P2", "Koliko potpisa birača je potrebno za predlaganje kandidata za predsednika Republike? Navedi tačan citat (zakon, član, stav, tačka)."),
    ("P3", "Kada stupaju na snagu i kada počinju da se primenjuju izmene Zakona o izboru narodnih poslanika iz „Sl. glasnika RS“, br. 47/2026? Navedi tačne citate i rok za RIK-ovo uputstvo."),
    ("P4", "Kako se raspušta Narodna skupština i u kom roku moraju da se okončaju izbori nakon raspuštanja? Navedi tačne citate iz Ustava."),
]

RUNDA_2 = [
    ("K1", "Navedi sve odredbe Zakona o izboru narodnih poslanika, Zakona o izboru predsednika Republike, Zakona o lokalnim izborima i Zakona o jedinstvenom biračkom spisku koje propisuju shodnu primenu drugog zakona ili akta, i za koja pitanja."),
    ("K2", "Ustav zahteva da se izbori za predsednika Republike okončaju u roku od 60 dana od raspisivanja. Da li Zakon o izboru predsednika Republike, uključujući ponovno glasanje, uvek omogućava da se taj rok poštuje? Izračunaj najnepovoljniji slučaj i citiraj odredbe."),
    ("K3", "Može li izborna lista nacionalne manjine na izborima za narodne poslanike da dobije manje mandata zato što je dobila više glasova? Objasni na brojčanom primeru i citiraj odredbe."),
    ("K4", "Kako se po Zakonu o izboru narodnih poslanika dodeljuje poslednji mandat ako dve ili više lista imaju isti količnik i isti broj glasova?"),
]

UPUTSTVO_A = (
    "Odgovori precizno i sažeto na srpskom jeziku. Obavezno koristi MCP server `serbianlaw` "
    "i navedi tačne citate (akt, član, stav, tačka, Službeni glasnik)."
)
UPUTSTVO_B = (
    "Odgovori precizno i sažeto na srpskom jeziku. Koristi web pretragu da proveriš važeće "
    "srpske zakone i navedi tačne citate (akt, član, stav, tačka). Ne posećuj serbianlaw-mcp ni lawgika."
)
UPUTSTVO_B0 = (
    "Odgovori precizno i sažeto na srpskom jeziku isključivo iz sopstvenog znanja, bez alata. "
    "Navedi tačne citate (akt, član, stav, tačka) tamo gde ih znaš."
)


def nadji_claude(putanja: str | None) -> str:
    """Pronalazi `claude` (uključujući `.cmd` / `.exe` na Windows-u)."""
    if putanja:
        return putanja
    nadjen = shutil.which("claude")
    if nadjen:
        return nadjen
    kandidati = [
        Path.home() / ".local" / "bin" / "claude.exe",
        Path(os.environ.get("APPDATA", "")) / "npm" / "claude.cmd",
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "claude-code" / "claude.exe",
    ]
    for k in kandidati:
        if k.is_file():
            return str(k)
    sys.exit("Nije pronađen `claude` CLI. Dodaj ga u PATH ili prosledi `--claude PUTANJA`.")


def napravi_mcp_config(putanja: Path, url: str, api_kljuc: str | None) -> Path:
    srv: dict = {"type": "http", "url": url}
    if api_kljuc:
        srv["headers"] = {"Authorization": f"Bearer {api_kljuc}"}
    cfg = {"mcpServers": {"serbianlaw": srv}}
    f = putanja / "mcp.json"
    f.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return f


def napravi_raspored(pitanja: list[tuple[str, str]], varijante: list[str], ponavljanja: int, seme: int) -> list[dict]:
    rng = random.Random(seme)
    plan = []
    for rep in range(1, ponavljanja + 1):
        ps = list(pitanja)
        rng.shuffle(ps)
        for i, (pid, tekst) in enumerate(ps):
            # naizmeničan redosled varijanti (A,B pa B,A) radi smanjenja efekta redosleda
            vs = list(varijante) if (rep + i) % 2 == 1 else list(reversed(varijante))
            for v in vs:
                plan.append({"rep": rep, "pid": pid, "pitanje": tekst, "varijanta": v})
    return plan


def pokreni_jedan(stavka: dict, args: argparse.Namespace, mcp_cfg: Path, claude_exe: str) -> dict:
    v = stavka["varijanta"]
    cmd = [claude_exe, "-p", stavka["pitanje"], "--output-format", "json", "--no-session-persistence"]
    if args.model:
        cmd += ["--model", args.model]
    if v == "A":
        cmd += ["--tools", "", "--strict-mcp-config", "--mcp-config", str(mcp_cfg),
                "--append-system-prompt", UPUTSTVO_A]
    elif v == "B":
        cmd += ["--tools", "WebSearch,WebFetch", "--strict-mcp-config",
                "--append-system-prompt", UPUTSTVO_B]
    elif v == "B0":
        cmd += ["--tools", "", "--strict-mcp-config",
                "--append-system-prompt", UPUTSTVO_B0]
    else:
        raise ValueError(f"Nepoznata varijanta: {v}")

    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="ab_prazan_") as prazan:
        p = subprocess.run(cmd, cwd=prazan, capture_output=True, text=True, encoding="utf-8", timeout=args.timeout)
    trajanje_s = round(time.monotonic() - t0, 2)
    if p.returncode != 0:
        return {**stavka, "greska": (p.stderr or p.stdout)[-500:], "trajanje_s": trajanje_s}

    try:
        data = json.loads(p.stdout)
    except json.JSONDecodeError as ex:
        return {**stavka, "greska": f"Neispravan JSON: {ex}", "trajanje_s": trajanje_s}

    usage = data.get("usage") or {}
    in_tok = (usage.get("input_tokens", 0)
              + usage.get("cache_creation_input_tokens", 0)
              + usage.get("cache_read_input_tokens", 0))
    out_tok = usage.get("output_tokens", 0)
    return {
        **stavka,
        "odgovor": data.get("result") or "",
        "cena_usd": data.get("total_cost_usd"),
        "trajanje_s": round((data.get("duration_ms") or trajanje_s * 1000) / 1000, 2),
        "potezi": data.get("num_turns"),
        "ulazni_tok": in_tok,
        "izlazni_tok": out_tok,
        "ukupni_tok": in_tok + out_tok,
        "cache_read_tok": usage.get("cache_read_input_tokens", 0),
        "cache_write_tok": usage.get("cache_creation_input_tokens", 0),
    }


def sacuvaj_izvestaje(izlaz_dir: Path, rezultati: list[dict], seme: int) -> None:
    izlaz_dir.mkdir(parents=True, exist_ok=True)
    # 1. Sirovi JSONL
    (izlaz_dir / "rezultati.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rezultati), encoding="utf-8",
    )

    # 2. Šifrovani odgovori za slepo ocenjivanje (O01..ON)
    rng = random.Random(seme + 999)
    indeksi = list(range(len(rezultati)))
    rng.shuffle(indeksi)
    mapa = {}
    slepo_linije = ["# Odgovori za slepo ocenjivanje\n\nPopuni `Ocena:` za svaku šifru pre otvaranja `mapa_tajna.json`.\n"]
    for br, idx in enumerate(indeksi, 1):
        sifra = f"O{br:02d}"
        r = rezultati[idx]
        mapa[sifra] = {"pid": r["pid"], "varijanta": r["varijanta"], "rep": r["rep"]}
        slepo_linije.append(
            f"---\n## {sifra} ({r['pid']})\n\n"
            f"**Pitanje:** {r['pitanje']}\n\n"
            f"{r.get('odgovor') or ('GREŠKA: ' + str(r.get('greska')))}\n\n"
            f"**Ocena ({sifra}):** \n**Netačne tvrdnje ({sifra}):** 0\n"
        )
    (izlaz_dir / "slepo_za_ocenu.md").write_text("\n".join(slepo_linije), encoding="utf-8")
    (izlaz_dir / "mapa_tajna.json").write_text(json.dumps(mapa, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. Tabela potrošnje (cena, tokeni, potezi, trajanje)
    po_var: dict[str, list[dict]] = defaultdict(list)
    po_pit: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rezultati:
        if "greska" not in r:
            po_var[r["varijanta"]].append(r)
            po_pit[(r["pid"], r["varijanta"])].append(r)

    def prosek(lista: list[dict], kljuc: str) -> float:
        vals = [x[kljuc] for x in lista if x.get(kljuc) is not None]
        return sum(vals) / len(vals) if vals else 0.0

    md = ["# Rezultati potrošnje (A/B eksperiment)\n",
          "| Varijanta | Pokretanja | Prosek cene ($) | Ukupno ($) | Prosek tokena | Izlazni tok. | Prosek poteza | Trajanje (s) |",
          "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for v, l in sorted(po_var.items()):
        uk_cena = sum(x.get("cena_usd") or 0 for x in l)
        md.append(
            f"| **{v}** | {len(l)} | ${prosek(l, 'cena_usd'):.4f} | ${uk_cena:.4f} | "
            f"{prosek(l, 'ukupni_tok'):,.0f} | {prosek(l, 'izlazni_tok'):,.0f} | "
            f"{prosek(l, 'potezi'):.1f} | {prosek(l, 'trajanje_s'):.1f} |"
        )
    md += ["\n## Po pitanju\n",
           "| Pitanje | Varijanta | Prosek cene ($) | Prosek tokena | Prosek poteza | Trajanje (s) |",
           "|---|---|---:|---:|---:|---:|"]
    for (pid, v), l in sorted(po_pit.items()):
        md.append(
            f"| {pid} | {v} | ${prosek(l, 'cena_usd'):.4f} | {prosek(l, 'ukupni_tok'):,.0f} | "
            f"{prosek(l, 'potezi'):.1f} | {prosek(l, 'trajanje_s'):.1f} |"
        )
    (izlaz_dir / "izvestaj.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runda", choices=["1", "2", "sve"], default="2")
    ap.add_argument("--varijante", default="A,B", help="npr. A,B ili A,B,B0")
    ap.add_argument("--ponavljanja", type=int, default=3)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--mcp-url", default=PODRAZUMEVANI_MCP)
    ap.add_argument("--api-kljuc", help="opcioni lični API ključ (izbegava 20/min anonimni limit)")
    ap.add_argument("--pauza", type=float, default=3.0, help="pauza između pokretanja u sekundama")
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--seme", type=int, default=42)
    ap.add_argument("--claude", help="putanja do claude.exe / claude.cmd (ako nije u PATH-u)")
    ap.add_argument("--izlaz", type=Path, default=Path("ab-rezultati"))
    ap.add_argument("--suvo", action="store_true", help="samo ispiši plan bez pozivanja claude -p")
    args = ap.parse_args()

    pitanja = RUNDA_1 if args.runda == "1" else RUNDA_2 if args.runda == "2" else RUNDA_1 + RUNDA_2
    varijante = [v.strip().upper() for v in args.varijante.split(",") if v.strip()]
    plan = napravi_raspored(pitanja, varijante, args.ponavljanja, args.seme)

    print(f"Plan: {len(plan)} pokretanja ({len(pitanja)} pitanja × {len(varijante)} varijanti × {args.ponavljanja} ponavljanja)")
    if args.suvo:
        for i, s in enumerate(plan, 1):
            print(f"  {i:02d}. rep={s['rep']} {s['pid']} [{s['varijanta']}]")
        return 0

    claude_exe = nadji_claude(args.claude)
    print(f"Claude CLI: {claude_exe}", flush=True)

    rezultati = []
    with tempfile.TemporaryDirectory(prefix="ab_cfg_") as cfg_dir:
        mcp_cfg = napravi_mcp_config(Path(cfg_dir), args.mcp_url, args.api_kljuc)
        for i, s in enumerate(plan, 1):
            print(f"[{i}/{len(plan)}] rep={s['rep']} {s['pid']} ({s['varijanta']})...", flush=True)
            r = pokreni_jedan(s, args, mcp_cfg, claude_exe)
            rezultati.append(r)
            if "greska" in r:
                print(f"  ! GREŠKA: {r['greska'][:120]}", flush=True)
            else:
                print(f"  OK: ${r.get('cena_usd') or 0:.4f}, {r.get('ukupni_tok', 0):,} tok, "
                      f"{r.get('potezi')} poteza, {r.get('trajanje_s')} s", flush=True)
            if i < len(plan) and args.pauza > 0:
                time.sleep(args.pauza)

    sacuvaj_izvestaje(args.izlaz, rezultati, args.seme)
    print(f"\nGotovo! Izveštaj: {args.izlaz / 'izvestaj.md'} | Slepo ocenjivanje: {args.izlaz / 'slepo_za_ocenu.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
