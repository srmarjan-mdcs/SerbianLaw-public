#!/usr/bin/env python3
"""Embedding stavova preko Workers AI REST API-ja → NDJSON za Vectorize.

Ulaz:  mcp/build/stavovi.jsonl (iz izgradi_indeks.py)
Izlaz: mcp/build/vektori.ndjson ({"id", "values", "metadata"} po liniji)

Potrebno u okruženju (GitHub Secrets ili lokalno, nikad u repou):
  CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN (dozvola: Workers AI Read)

Zatim:
  npx wrangler vectorize insert serbianlaw-stavovi --file build/vektori.ndjson

Model se bira argumentom --model (podrazumevano @cf/baai/bge-m3, 1024 dim);
isti model mora biti u EMBEDDING_MODEL Workera.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

MCP = Path(__file__).resolve().parent.parent


def embed(model: str, tekstovi: list[str], nalog: str, token: str) -> list[list[float]]:
    url = f"https://api.cloudflare.com/client/v4/accounts/{nalog}/ai/run/{model}"
    telo = json.dumps({"text": tekstovi}).encode()
    for pokusaj in range(5):
        req = urllib.request.Request(url, data=telo, method="POST", headers={
            "Authorization": f"Bearer {token}", "Content-Type": "application/json",
        })
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                odg = json.load(r)
            return odg["result"]["data"]
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and pokusaj < 4:
                time.sleep(2 ** pokusaj)
                continue
            raise SystemExit(f"Workers AI greška {e.code}: {e.read()[:500]!r}")
    raise SystemExit("Workers AI: previše neuspešnih pokušaja")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="@cf/baai/bge-m3")
    ap.add_argument("--serija", type=int, default=50, help="broj tekstova po pozivu")
    ap.add_argument("--ulaz", default=str(MCP / "build" / "stavovi.jsonl"))
    ap.add_argument("--izlaz", default=str(MCP / "build" / "vektori.ndjson"))
    args = ap.parse_args()

    nalog = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not nalog or not token:
        print("Postavite CLOUDFLARE_ACCOUNT_ID i CLOUDFLARE_API_TOKEN.", file=sys.stderr)
        return 1

    stavovi = [json.loads(l) for l in Path(args.ulaz).read_text(encoding="utf-8").splitlines() if l.strip()]
    znakova = 0
    with open(args.izlaz, "w", encoding="utf-8", newline="\n") as out:
        for i in range(0, len(stavovi), args.serija):
            deo = stavovi[i:i + args.serija]
            vektori = embed(args.model, [s["tekst"] for s in deo], nalog, token)
            for s, v in zip(deo, vektori):
                out.write(json.dumps({"id": s["id"], "values": v,
                                      "metadata": {"akt": s["akt"], "clan": s["clan"]}}) + "\n")
            znakova += sum(len(s["tekst"]) for s in deo)
            print(f"\r{min(i + args.serija, len(stavovi))}/{len(stavovi)}", end="", file=sys.stderr)
    print(f"\nUpisano {len(stavovi)} vektora ({znakova} znakova) → {args.izlaz}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
