#!/usr/bin/env python3
r"""A/B eksperiment efikasnosti SerbianLaw MCP servera preko `claude -p`.

Pokreće svako pitanje u praznom privremenom folderu, u novoj sesiji, sa
naizmeničnim redosledom varijanti:
  A  = samo MCP (`--allowedTools mcp__serbianlaw`, `--tools ""`)
  B  = WebSearch/WebFetch bez MCP (`--allowedTools WebSearch,WebFetch`)
  B0 = bez alata (`--tools ""`)

Koristi `--output-format stream-json --verbose` da bi zabeležio stvarne pozive
alata (`tool_use`), cenu ($), tokene, broj poteza i trajanje, i automatski
označava nevažeća pokretanja (npr. A bez ijednog MCP poziva, ili B koji je
otvarao `serbianlaw-mcp` / `lawgika`).

API ključ se čita iz promenljive okruženja `SERBIANLAW_API_KLJUC` ili iz fajla
`--api-kljuc-fajl` (nikad preko argumenta komandne linije).

Primeri:
  # Runda 2 (K1-K4) + holdout Runda 3 (N1-N3), A vs B, 3 ponavljanja:
  python mcp/skripte/ab_eksperiment.py --runda 2 --varijante A,B --ponavljanja 3 --api-kljuc-fajl C:\src\serbianlaw-kljuc.txt

  # Holdout pitanja (nisu korišćena pri optimizaciji MCP-a):
  python mcp/skripte/ab_eksperiment.py --runda 3 --varijante A,B --ponavljanja 3

  # Brza proba (bez pozivanja Claude-a):
  python mcp/skripte/ab_eksperiment.py --runda 2 --ponavljanja 1 --suvo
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
from collections import Counter, defaultdict
from pathlib import Path

PODRAZUMEVANI_MCP = "https://serbianlaw-mcp.lawgika.workers.dev/mcp"
ZABRANJENI_DOMENI_B = ("serbianlaw-mcp", "lawgika.pages.dev", "srmarjan-mdcs/SerbianLaw")

# Runda 1: pitanja runde 1, preformulisana u odnosu na merenje od 6. 12. (ne porediti direktno sa tim brojevima)
RUNDA_1 = [
    ("P1", "Ko prema Ustavu Republike Srbije ima pravo da bira i da bude biran? Navedi tačan citat."),
    ("P2", "Koliko potpisa birača je potrebno za predlaganje kandidata za predsednika Republike? Navedi tačan citat."),
    ("P3", "Kada stupaju na snagu i kada počinju da se primenjuju izmene Zakona o izboru narodnih poslanika iz „Sl. glasnika RS“, br. 47/2026? Navedi tačne citate."),
    ("P4", "Kako se raspušta Narodna skupština i u kom roku moraju da se okončaju izbori nakon raspuštanja? Navedi tačne citate iz Ustava."),
]

# Runda 2: složena pitanja (mcp-ab-runda2-pitanja.md)
RUNDA_2 = [
    ("K1", "Navedi sve odredbe Zakona o izboru narodnih poslanika, Zakona o izboru predsednika Republike, Zakona o lokalnim izborima i Zakona o jedinstvenom biračkom spisku koje propisuju shodnu primenu drugog zakona ili akta, i za koja pitanja."),
    ("K2", "Ustav zahteva da se izbori za predsednika Republike okončaju u roku od 60 dana od raspisivanja. Da li Zakon o izboru predsednika Republike, uključujući ponovno glasanje, uvek omogućava da se taj rok poštuje? Izračunaj najnepovoljniji slučaj i citiraj odredbe."),
    ("K3", "Može li izborna lista nacionalne manjine na izborima za narodne poslanike da dobije manje mandata zato što je dobila više glasova? Objasni na brojčanom primeru i citiraj odredbe."),
    ("K4", "Kako se po Zakonu o izboru narodnih poslanika dodeljuje poslednji mandat ako dve ili više lista imaju isti količnik i isti broj glasova?"),
]

# Runda 3 (holdout): nova složena pitanja istog tipa koja nisu korišćena pri optimizaciji MCP-a
RUNDA_3 = [
    ("N1", "Na koje se odredbe Zakona o jedinstvenom biračkom spisku i za koja pitanja poziva Zakon o lokalnim izborima? Navedi tačne citate."),
    ("N2", "Uporedi rokove za podnošenje prigovora i odlučivanje po prigovoru (i rok za žalbu sudu) u Zakonu o izboru narodnih poslanika, Zakonu o izboru predsednika Republike i Zakonu o lokalnim izborima. Citiraj odredbe."),
    ("N3", "Koje su razlike u uslovima za predlaganje i proglašenje izborne liste (broj potpisa, rok podnošenja, ko može biti predlagač) između Zakona o izboru narodnih poslanika i Zakona o lokalnim izborima? Citiraj odredbe."),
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


def ucitaj_kljuc(fajl: Path | None) -> str | None:
    if fajl:
        return fajl.read_text(encoding="utf-8").strip() or None
    return os.environ.get("SERBIANLAW_API_KLJUC", "").strip() or None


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


def parsiraj_stream_json(stdout: str) -> tuple[dict | None, dict[str, int], list[str], list[dict]]:
    """Čita NDJSON iz `--output-format stream-json --verbose`: poslednji `result`
    događaj, broj `tool_use` poziva po imenu alata, URL-ove iz WebFetch/WebSearch
    i neuspele pozive alata (`tool_result` sa `is_error`: alat, argumenti, tekst greške)."""
    rezultat = None
    alati: Counter[str] = Counter()
    web_urlovi: list[str] = []
    pozivi: dict[str, dict] = {}
    greske_alata: list[dict] = []
    for linija in stdout.splitlines():
        linija = linija.strip()
        if not linija:
            continue
        try:
            ev = json.loads(linija)
        except json.JSONDecodeError:
            continue
        if ev.get("type") == "result":
            rezultat = ev
        msg = ev.get("message") if isinstance(ev.get("message"), dict) else None
        if msg and isinstance(msg.get("content"), list):
            for blok in msg["content"]:
                if isinstance(blok, dict) and blok.get("type") == "tool_result" and blok.get("is_error"):
                    poziv = pozivi.get(str(blok.get("tool_use_id")), {})
                    sadrzaj = blok.get("content")
                    if isinstance(sadrzaj, list):
                        sadrzaj = " ".join(str(d.get("text", "")) for d in sadrzaj if isinstance(d, dict))
                    greske_alata.append({**poziv, "greska": str(sadrzaj)[:1000]})
                if isinstance(blok, dict) and blok.get("type") == "tool_use":
                    ime = str(blok.get("name") or "")
                    alati[ime] += 1
                    pozivi[str(blok.get("id"))] = {"alat": ime, "argumenti": blok.get("input")}
                    inp = blok.get("input") or {}
                    if isinstance(inp, dict):
                        for k in ("url", "query"):
                            if inp.get(k):
                                web_urlovi.append(str(inp[k]))
    return rezultat, dict(alati), web_urlovi, greske_alata


def pokreni_jedan(stavka: dict, args: argparse.Namespace, mcp_cfg: Path, claude_exe: str) -> dict:
    v = stavka["varijanta"]
    cmd = [
        claude_exe, "-p", stavka["pitanje"],
        "--output-format", "stream-json", "--verbose",
        "--no-session-persistence",
    ]
    if args.model:
        cmd += ["--model", args.model]
    if v == "A":
        cmd += ["--tools", "", "--strict-mcp-config", "--mcp-config", str(mcp_cfg),
                "--allowedTools", "mcp__serbianlaw",
                "--append-system-prompt", UPUTSTVO_A]
    elif v == "B":
        cmd += ["--tools", "WebSearch,WebFetch", "--strict-mcp-config",
                "--allowedTools", "WebSearch,WebFetch",
                "--append-system-prompt", UPUTSTVO_B]
    elif v == "B0":
        cmd += ["--tools", "", "--strict-mcp-config",
                "--append-system-prompt", UPUTSTVO_B0]
    else:
        raise ValueError(f"Nepoznata varijanta: {v}")

    t0 = time.monotonic()
    try:
        with tempfile.TemporaryDirectory(prefix="ab_prazan_") as prazan:
            p = subprocess.run(cmd, cwd=prazan, capture_output=True, text=True, encoding="utf-8", timeout=args.timeout)
    except subprocess.TimeoutExpired:
        return {**stavka, "greska": f"Timeout ({args.timeout}s)", "trajanje_s": round(time.monotonic() - t0, 2)}
    trajanje_s = round(time.monotonic() - t0, 2)
    if p.returncode != 0:
        return {**stavka, "greska": (p.stderr or p.stdout)[-500:], "trajanje_s": trajanje_s}

    data, alati, web_urlovi, greske_alata = parsiraj_stream_json(p.stdout)
    if not data:
        return {**stavka, "greska": "Nema `result` događaja u stream-json izlazu", "trajanje_s": trajanje_s}

    # Provera validnosti varijante na osnovu stvarnih poziva alata
    nevazece_razlog = None
    mcp_poziva = sum(c for k, c in alati.items() if k.startswith("mcp__serbianlaw"))
    if v == "A" and mcp_poziva == 0:
        nevazece_razlog = "Varijanta A nema nijedan MCP poziv"
    elif v == "B" and any(z in u.lower() for u in web_urlovi for z in ZABRANJENI_DOMENI_B):
        nevazece_razlog = "Varijanta B je pristupila zabranjenom domenu (serbianlaw/lawgika)"
    elif v == "B0" and sum(alati.values()) > 0:
        nevazece_razlog = f"Varijanta B0 je pozvala alate: {alati}"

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
        "alati": alati,
        "poziva_alata": sum(alati.values()),
        "greske_alata": greske_alata,
        "nevazece": nevazece_razlog,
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
    slepo_linije = [
        "# Odgovori za slepo ocenjivanje\n",
        "Popuni `Ocena` i `Netačne tvrdnje` za svaku šifru pre otvaranja `mapa_tajna.json`.",
        "Pokretanja sa greškom oceniti sa `0`.\n",
    ]
    for br, idx in enumerate(indeksi, 1):
        sifra = f"O{br:02d}"
        r = rezultati[idx]
        mapa[sifra] = {
            "pid": r["pid"], "varijanta": r["varijanta"], "rep": r["rep"],
            "greska": r.get("greska"), "nevazece": r.get("nevazece"),
        }
        slepo_linije.append(
            f"---\n## {sifra} ({r['pid']})\n\n"
            f"**Pitanje:** {r['pitanje']}\n\n"
            f"{r.get('odgovor') or ('GREŠKA: ' + str(r.get('greska')))}\n\n"
            f"**Ocena ({sifra}):** \n**Netačne tvrdnje ({sifra}):** \n"
        )
    (izlaz_dir / "slepo_za_ocenu.md").write_text("\n".join(slepo_linije), encoding="utf-8")
    (izlaz_dir / "mapa_tajna.json").write_text(json.dumps(mapa, ensure_ascii=False, indent=2), encoding="utf-8")

    # 3. Tabela potrošnje (sa kolonama greške i nevažeće)
    sve_var: dict[str, list[dict]] = defaultdict(list)
    sve_pit: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for r in rezultati:
        sve_var[r["varijanta"]].append(r)
        sve_pit[(r["pid"], r["varijanta"])].append(r)

    def prosek(lista: list[dict], kljuc: str) -> float:
        vals = [x[kljuc] for x in lista if x.get(kljuc) is not None]
        return sum(vals) / len(vals) if vals else 0.0

    md = [
        "# Rezultati potrošnje (A/B eksperiment)\n",
        "| Varijanta | Ukupno | Greške | Nevažeće | Prosek cene ($) | Ukupno ($) | Prosek tokena | Izlazni tok. | Prosek poteza | Pozivi alata | Trajanje (s) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for v, svi in sorted(sve_var.items()):
        gr = sum(1 for x in svi if "greska" in x)
        nev = sum(1 for x in svi if x.get("nevazece"))
        ok = [x for x in svi if "greska" not in x and not x.get("nevazece")]
        uk_cena = sum(x.get("cena_usd") or 0 for x in ok)
        md.append(
            f"| **{v}** | {len(svi)} | {gr} | {nev} | ${prosek(ok, 'cena_usd'):.4f} | ${uk_cena:.4f} | "
            f"{prosek(ok, 'ukupni_tok'):,.0f} | {prosek(ok, 'izlazni_tok'):,.0f} | "
            f"{prosek(ok, 'potezi'):.1f} | {prosek(ok, 'poziva_alata'):.1f} | {prosek(ok, 'trajanje_s'):.1f} |"
        )
    md += [
        "\n## Po pitanju\n",
        "| Pitanje | Varijanta | Greške | Nevažeće | Prosek cene ($) | Prosek tokena | Prosek poteza | Pozivi alata | Trajanje (s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for (pid, v), svi in sorted(sve_pit.items()):
        gr = sum(1 for x in svi if "greska" in x)
        nev = sum(1 for x in svi if x.get("nevazece"))
        ok = [x for x in svi if "greska" not in x and not x.get("nevazece")]
        md.append(
            f"| {pid} | {v} | {gr} | {nev} | ${prosek(ok, 'cena_usd'):.4f} | {prosek(ok, 'ukupni_tok'):,.0f} | "
            f"{prosek(ok, 'potezi'):.1f} | {prosek(ok, 'poziva_alata'):.1f} | {prosek(ok, 'trajanje_s'):.1f} |"
        )
    (izlaz_dir / "izvestaj.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runda", choices=["1", "2", "3", "sve"], default="2",
                    help="1 (P1-P4), 2 (K1-K4), 3 (holdout N1-N3), ili sve")
    ap.add_argument("--varijante", default="A,B", help="npr. A,B ili A,B,B0")
    ap.add_argument("--ponavljanja", type=int, default=3)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--mcp-url", default=PODRAZUMEVANI_MCP)
    ap.add_argument("--api-kljuc-fajl", type=Path, help="fajl sa ličnim API ključem (alternativa: env SERBIANLAW_API_KLJUC)")
    ap.add_argument("--pauza", type=float, default=3.0, help="pauza između pokretanja u sekundama")
    ap.add_argument("--timeout", type=int, default=240)
    ap.add_argument("--seme", type=int, default=42)
    ap.add_argument("--claude", help="putanja do claude.exe / claude.cmd (ako nije u PATH-u)")
    ap.add_argument("--izlaz", type=Path, default=Path("ab-rezultati"))
    ap.add_argument("--suvo", action="store_true", help="samo ispiši plan bez pozivanja claude -p")
    args = ap.parse_args()

    mape_rundi = {"1": RUNDA_1, "2": RUNDA_2, "3": RUNDA_3, "sve": RUNDA_1 + RUNDA_2 + RUNDA_3}
    pitanja = mape_rundi[args.runda]
    varijante = [v.strip().upper() for v in args.varijante.split(",") if v.strip()]
    plan = napravi_raspored(pitanja, varijante, args.ponavljanja, args.seme)

    print(f"Plan: {len(plan)} pokretanja ({len(pitanja)} pitanja × {len(varijante)} varijanti × {args.ponavljanja} ponavljanja)")
    if args.suvo:
        for i, s in enumerate(plan, 1):
            print(f"  {i:02d}. rep={s['rep']} {s['pid']} [{s['varijanta']}]")
        return 0

    claude_exe = nadji_claude(args.claude)
    api_kljuc = ucitaj_kljuc(args.api_kljuc_fajl)
    print(f"Claude CLI: {claude_exe} | API ključ: {'da' if api_kljuc else 'anonimno'}", flush=True)

    rezultati = []
    with tempfile.TemporaryDirectory(prefix="ab_cfg_") as cfg_dir:
        mcp_cfg = napravi_mcp_config(Path(cfg_dir), args.mcp_url, api_kljuc)
        for i, s in enumerate(plan, 1):
            print(f"[{i}/{len(plan)}] rep={s['rep']} {s['pid']} ({s['varijanta']})...", flush=True)
            r = pokreni_jedan(s, args, mcp_cfg, claude_exe)
            rezultati.append(r)
            if "greska" in r:
                print(f"  ! GREŠKA: {r['greska'][:120]}", flush=True)
            elif r.get("nevazece"):
                print(f"  ! NEVAŽEĆE: {r['nevazece']}", flush=True)
            else:
                print(f"  OK: ${r.get('cena_usd') or 0:.4f}, {r.get('ukupni_tok', 0):,} tok, "
                      f"{r.get('potezi')} poteza, {r.get('poziva_alata')} alata, {r.get('trajanje_s')} s", flush=True)
            if i < len(plan) and args.pauza > 0:
                time.sleep(args.pauza)

    sacuvaj_izvestaje(args.izlaz, rezultati, args.seme)
    print(f"\nGotovo! Izveštaj: {args.izlaz / 'izvestaj.md'} | Slepo ocenjivanje: {args.izlaz / 'slepo_za_ocenu.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
