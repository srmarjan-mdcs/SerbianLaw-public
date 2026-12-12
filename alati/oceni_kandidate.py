#!/usr/bin/env python3
"""Korak 1b detekcije kolizija: LLM ocena kandidata (Claude, Message Batches API).

Ulaz:  kolizije/kandidati.json, kolizije/kandidati-korpus.json i korpus (tekst stavova).
Izlaz: kolizije/ocene-llm.json – po kandidatu: ocena, pravilo kolizije, obrazloženje,
       da li je formalizabilno (za Lean), model i heševi oba teksta.

Ocena važi dok se tekst nijedne od dve odredbe ne promeni (heš), pa ponovno
pokretanje posle izmene korpusa šalje samo nove i izmenjene parove.

Dva prolaza (podrazumevano): brži model ocenjuje sve, jači model ponovo ocenjuje
samo one koje je prvi označio kao koliziju; u registar ide ocena jačeg modela.

Pokretanje:
  python3 alati/oceni_kandidate.py --procena          broj parova i procena troška, bez poziva API-ja
  python3 alati/oceni_kandidate.py --najvise 5000     ocena (treba ANTHROPIC_API_KEY)

LLM ocena NIJE pravno mišljenje ni dokaz: na sajtu je označena kao „LLM ocena“,
a potvrda je Lean (za formalizabilne) ili stručna ocena.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "alati"))
from kandidati_korpus import norm_hash  # noqa: E402

OCENE = ROOT / "kolizije" / "ocene-llm.json"
PRVI_MODEL = os.environ.get("OCENA_MODEL", "claude-haiku-5-5")
DRUGI_MODEL = os.environ.get("OCENA_DRUGI_MODEL", "claude-opus-5-5")
# Batch API (50% popusta), USD po milion tokena: (ulaz, izlaz)
CENE = {"claude-haiku-5-5": (0.05, 0.25), "claude-sonnet-5-5": (1.0, 5.0), "claude-opus-5-5": (2.0, 10.0)}

SISTEM = """Ti si pravni analitičar za propise Republike Srbije. Dobijaš dve odredbe iz različitih akata \
(stav, sa nazivom akta, člana i brojem „Službenog glasnika“) i signal koji je pretraga našla. \
Proceni da li su odredbe u koliziji.

Ocene:
- "kolizija": obe odredbe uređuju ISTO pitanje za ISTE subjekte i situacije, a propisuju nešto nespojivo \
(npr. različit rok za istu radnju istog organa, jedna dopušta a druga zabranjuje isto ponašanje), \
i nijedno pravilo kolizije to ne razrešava očigledno.
- "razlika-dopustena": isto pitanje, ali razliku razrešava pravilo (lex specialis: posebni zakon za \
posebnu oblast; lex posterior: noviji akt; lex superior: viši akt; izričit izuzetak ili upućivanje).
- "nije-ista-materija": odredbe samo liče po formulaciji, a uređuju različite postupke, organe, subjekte \
ili predmete (to je najčešći slučaj; npr. rok za žalbu u dva različita upravna postupka).

Budi strog: „kolizija“ samo kada bi primena jedne odredbe na istu činjenicu značila kršenje druge. \
Obrazloženje: jedna ili dve rečenice na srpskom (latinica), sa oznakama odredbi (npr. „čl. 19 st. 2 ZDPF“). \
"formalizabilno" je true ako se razlika svodi na brojeve, rokove, pragove ili iznose koje Lean može da uporedi."""

SEMA = {
    "type": "object",
    "properties": {
        "ocena": {"type": "string", "enum": ["kolizija", "razlika-dopustena", "nije-ista-materija"]},
        "pravilo": {"type": "string", "enum": ["lex superior", "lex specialis", "lex posterior", "izuzetak", "nijedno"]},
        "obrazlozenje": {"type": "string"},
        "formalizabilno": {"type": "boolean"},
    },
    "required": ["ocena", "pravilo", "obrazlozenje", "formalizabilno"],
    "additionalProperties": False,
}


def korpus_tekstovi(potrebni: set[str]) -> tuple[dict[str, dict], dict[str, dict]]:
    stavovi, akti = {}, {}
    for meta_path in sorted((ROOT / "propisi").glob("**/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        prefiks = meta["id"] + "/"
        if not any(p.startswith(prefiks) for p in potrebni):
            continue
        gl = meta.get("sluzbeni_glasnik") or []
        akti[meta["id"]] = {"naziv": meta["naziv"], "glasnici": ", ".join(g["broj"] for g in gl)}
        cl = json.loads((meta_path.parent / "clanovi.json").read_text(encoding="utf-8"))
        for c in cl["clanovi"]:
            for st in c.get("stavovi", []):
                if st["id"] in potrebni:
                    tekst = " ".join([st["tekst"]] + [t["tekst"] for t in st["tacke"]])
                    stavovi[st["id"]] = {"tekst": tekst, "clan": c.get("broj"), "naslov": c.get("naslov") or "",
                                         "akt": meta["id"]}
    return stavovi, akti


def parovi_kandidata() -> list[dict]:
    out = []
    pilot = json.loads((ROOT / "kolizije" / "kandidati.json").read_text(encoding="utf-8"))["kandidati"]
    for k in pilot:
        out.append({"id": k["id"], "a": k["visa"] if "visa" in k else k["prva"],
                    "b": k["niza"] if "niza" in k else k["druga"], "signal": k["opis"], "odnos": k["odnos"]})
    p = ROOT / "kolizije" / "kandidati-korpus.json"
    if p.exists():
        vidjeno = {k["id"] for k in out}
        for k in json.loads(p.read_text(encoding="utf-8"))["kandidati"]:
            if k["id"] not in vidjeno:
                out.append({"id": k["id"], "a": k["prva"], "b": k["druga"], "signal": k["opis"], "odnos": k["odnos"]})
    return out


def poruka(par: dict, stavovi: dict, akti: dict) -> str:
    def blok(oznaka: str, x: dict) -> str:
        s = stavovi[x["id"]]
        a = akti[s["akt"]]
        st = x["id"].rsplit("/st-", 1)[-1]
        return (f"{oznaka}: {a['naziv']} („Sl. glasnik RS“, br. {a['glasnici']}), čl. {s['clan']} st. {st}"
                f"{' – ' + s['naslov'] if s['naslov'] else ''}\n{s['tekst']}")
    return (f"{blok('ODREDBA A', par['a'])}\n\n{blok('ODREDBA B', par['b'])}\n\n"
            f"Signal pretrage: {par['signal']}\nOdnos akata u hijerarhiji: {par['odnos']}")


def ucitaj_ocene() -> dict[str, dict]:
    if not OCENE.exists():
        return {}
    return {o["id"]: o for o in json.loads(OCENE.read_text(encoding="utf-8"))["ocene"]}


def sacuvaj(ocene: dict[str, dict]) -> None:
    OCENE.write_text(json.dumps({"generisano_alatom": "alati/oceni_kandidate.py",
                                 "ocene": [ocene[k] for k in sorted(ocene)]}, ensure_ascii=False, indent=1) + "\n",
                     encoding="utf-8")


def oceni(parovi: list[dict], stavovi: dict, akti: dict, model: str, effort: str) -> dict[str, dict]:
    import anthropic
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request

    client = anthropic.Anthropic()
    sistem = [{"type": "text", "text": SISTEM, "cache_control": {"type": "ephemeral"}}]
    out: dict[str, dict] = {}
    for od in range(0, len(parovi), 10_000):
        deo = parovi[od:od + 10_000]
        batch = client.messages.batches.create(requests=[
            Request(custom_id=p["id"], params=MessageCreateParamsNonStreaming(
                model=model, max_tokens=4000, system=sistem,
                output_config={"effort": effort, "format": {"type": "json_schema", "schema": SEMA}},
                messages=[{"role": "user", "content": poruka(p, stavovi, akti)}]))
            for p in deo])
        print(f"batch {batch.id}: {len(deo)} parova ({model})", file=sys.stderr)
        while True:
            b = client.messages.batches.retrieve(batch.id)
            if b.processing_status == "ended":
                break
            time.sleep(60)
        po_id = {p["id"]: p for p in deo}
        for r in client.messages.batches.results(batch.id):
            if r.result.type != "succeeded":
                print(f"  {r.custom_id}: {r.result.type}", file=sys.stderr)
                continue
            msg = r.result.message
            if msg.stop_reason != "end_turn":
                print(f"  {r.custom_id}: {msg.stop_reason}", file=sys.stderr)
                continue
            tekst = next((c.text for c in msg.content if c.type == "text"), "")
            try:
                o = json.loads(tekst)
            except json.JSONDecodeError:
                print(f"  {r.custom_id}: neispravan JSON", file=sys.stderr)
                continue
            p = po_id[r.custom_id]
            out[p["id"]] = {"id": p["id"], **o, "model": model,
                            "odredbe": [p["a"]["id"], p["b"]["id"]],
                            "tekst_hash": [p["a"]["tekst_hash"], p["b"]["tekst_hash"]]}
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--procena", action="store_true", help="samo broj parova i procena troška")
    ap.add_argument("--najvise", type=int, default=5000, help="najviše parova u jednom pokretanju (granica troška)")
    ap.add_argument("--model", default=PRVI_MODEL)
    ap.add_argument("--drugi-model", default=DRUGI_MODEL, help="'' za samo jedan prolaz")
    a = ap.parse_args(argv)

    parovi = parovi_kandidata()
    stavovi, akti = korpus_tekstovi({x["id"] for p in parovi for x in (p["a"], p["b"])})
    parovi = [p for p in parovi if p["a"]["id"] in stavovi and p["b"]["id"] in stavovi]
    for p in parovi:  # pilot kandidati nose heš; korpus ga računa isto (norm_hash)
        for x in (p["a"], p["b"]):
            x.setdefault("tekst_hash", norm_hash(stavovi[x["id"]]["tekst"]))
    ocene = ucitaj_ocene()
    nove = [p for p in parovi if ocene.get(p["id"], {}).get("tekst_hash") != [p["a"]["tekst_hash"], p["b"]["tekst_hash"]]]
    ulaz = sum(len(poruka(p, stavovi, akti)) for p in nove) / 3.2 + 450 * len(nove)  # ~3,2 znaka po tokenu
    izlaz = 250 * len(nove)
    print(f"{len(parovi)} kandidata, {len(nove)} bez važeće ocene; ~{ulaz / 1e6:.2f} M ulaznih i "
          f"~{izlaz / 1e6:.2f} M izlaznih tokena", file=sys.stderr)
    for m, (cu, ci) in CENE.items():
        print(f"  {m}: ~{ulaz / 1e6 * cu + izlaz / 1e6 * ci:.2f} USD (Batch API)", file=sys.stderr)
    if a.procena or not nove:
        return 0
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("ANTHROPIC_API_KEY nije postavljen: preskačem LLM ocenu.", file=sys.stderr)
        return 0

    nove = nove[:a.najvise]
    prve = oceni(nove, stavovi, akti, a.model, "low")
    if a.drugi_model and a.drugi_model != a.model:
        kolizije = [p for p in nove if prve.get(p["id"], {}).get("ocena") == "kolizija"]
        if kolizije:
            prve.update(oceni(kolizije, stavovi, akti, a.drugi_model, "medium"))
    ocene.update(prve)
    sacuvaj(ocene)
    from collections import Counter
    print(f"ocenjeno {len(prve)}: {dict(Counter(o['ocena'] for o in prve.values()))}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
