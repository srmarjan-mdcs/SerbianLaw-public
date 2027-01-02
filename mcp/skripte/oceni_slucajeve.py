#!/usr/bin/env python3
"""Nalazi li MCP sve odredbe potrebne za tačan odgovor na stvarnu životnu situaciju (test/slucajevi.json).

Dva načina: `doslovno` (pitanje građanina u `upit`) i `razlozeno` (isto pitanje razloženo na jezik propisa, kako
uputstvo servera traži od asistenta, jednim pozivom sa `upiti`). Citate u odgovorima proverava `testovi/test_slucajevi.py`.

Za razliku od `siri_upiti.json` (jedno pitanje, jedna odredba), slučaj traži sve delove odgovora: pravilo, rok,
izuzetak.

    python3 mcp/skripte/oceni_slucajeve.py [--url http://localhost:8787] [--nacin doslovno] [--izlaz rezultat.json]
"""
from __future__ import annotations

import argparse
import json
import os
import time
import urllib.request
from pathlib import Path

MCP = Path(__file__).resolve().parent.parent


def alat(url: str, ime: str, ulaz: dict) -> dict:
    """Jedan poziv MCP alata."""
    telo = {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": ime, "arguments": ulaz}}
    zag = {"content-type": "application/json", "accept": "application/json, text/event-stream", "user-agent": "serbianlaw-ocena"}
    if k := os.environ.get("API_KLJUC"):
        zag["authorization"] = f"Bearer {k}"
    with urllib.request.urlopen(urllib.request.Request(f"{url}/mcp", json.dumps(telo).encode(), zag), timeout=60) as r:
        odg = r.read().decode("utf-8")
    red = next(x[6:] for x in odg.splitlines() if x.startswith("data: ")) if "data: " in odg else odg
    return json.loads(json.loads(red)["result"]["content"][0]["text"])


def rang(nadjeni: list[str], odredbe: list[str]) -> int | None:
    return min((nadjeni.index(o) + 1 for o in odredbe if o in nadjeni), default=None)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="https://serbianlaw-mcp.lawgika.workers.dev")
    ap.add_argument("--nacin", choices=["doslovno", "razlozeno"], default="razlozeno")
    ap.add_argument("--pauza", type=float, default=3.2, help="sekundi između poziva (20 u minuti bez ključa)")
    ap.add_argument("--izlaz", type=Path)
    a = ap.parse_args()
    slucajevi = json.loads((MCP / "test" / "slucajevi.json").read_text(encoding="utf-8"))["slucajevi"]
    celih = tacaka = nadjeno = isti_clan = 0
    zapis = []
    for i, s in enumerate(slucajevi):
        if i:
            time.sleep(a.pauza)
        r = alat(a.url, "pretrazi", {"upit": s["pitanje"]} if a.nacin == "doslovno" else {"upiti": s["pravna_pitanja"]})
        if "greska" in r:
            raise SystemExit(f"{s['id']}: {r}")
        ids = [x["citat"]["id"] if "citat" in x else x["id"] for p in r.get("pitanja", [r]) for x in p["rezultati"]]
        clanovi = {x.rsplit("/st-", 1)[0] for x in ids}
        rangovi = [rang(ids, t["odredbe"]) for t in s["potrebno"]]
        u_clanu = [bool(clanovi & {o.rsplit("/st-", 1)[0] for o in t["odredbe"]}) for t in s["potrebno"]]
        tacaka += len(rangovi)
        nadjeno += sum(x is not None for x in rangovi)
        isti_clan += sum(u_clanu)
        celih += all(rangovi)
        zapis.append({"id": s["id"], "rangovi": rangovi, "u_clanu": u_clanu, "rezultati": ids, "semantika": r.get("semantika")})
        nema = [t["sta"] + (" (član da, stav ne)" if c else "") for t, x, c in zip(s["potrebno"], rangovi, u_clanu) if x is None]
        print(f"{s['id']:26} {rangovi}" + (f"  NEMA: {'; '.join(nema)}\n{'':28}prvi: {', '.join(ids[:4])}" if nema else ""))
    print(f"\n{a.nacin}: ceo odgovor iz prvog poziva: {celih}/{len(slucajevi)}; potrebnih odredbi: {nadjeno}/{tacaka}; "
          f"bar tačan član: {isti_clan}/{tacaka}")
    if a.izlaz:
        a.izlaz.write_text(json.dumps(zapis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
