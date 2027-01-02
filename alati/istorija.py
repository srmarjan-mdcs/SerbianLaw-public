#!/usr/bin/env python3
"""Istorija verzija na nivou člana: `propisi/**/istorija.json` (docs/arhitektura.md, „Verzije“).

`clanovi.json` je uvek najnoviji prečišćeni tekst. Kad `prati_glasnik.py` upiše novu verziju akta,
prethodni tekst **izmenjenih i brisanih** članova ide u `istorija.json` (nepromenjeni se ne kopiraju):

    {"akt": "…",
     "verzije": [{"verzija": "71/2026", "vazi_od": "2026-08-01", "vazi_do": "2026-12-26"},
                 {"verzija": "129/2026", "vazi_od": "2026-12-26", "vazi_do": null}],
     "clanovi": [{"id": "…/cl-5", "promena": "izmenjen", "verzija": "71/2026", "vazi_od": "2026-08-01",
                  "vazi_do": "2026-12-26", "zamenila": "129/2026", "clan": {…član kako je glasio…}},
                 {"id": "…/cl-5a", "promena": "dodat", "zamenila": "129/2026", "vazi_od": "2026-12-26"}]}

`vazi_od` je dan od kog PIS primenjuje verziju, `vazi_do` prvi dan kada više ne važi (poluotvoren
interval). Kad početak verzije nije poznat, član može imati `tekst_od`: dan od kog taj tekst najkasnije važi
(usklađeni iznosi, `uskladi_iznose`). Verzija sa `"preuzeta": false` je postojala između dva praćenja, a njen tekst nemamo
(PIS ne daje tekst ranijih verzija bez pretplate): za to vreme tekst izmenjenih članova nije poznat.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ingest import delovi_stava

IME = "istorija.json"


def _n(s: str | None) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def _tacka(t: dict) -> tuple:
    return (_n(t["tekst"]), tuple(_tacka(p) for p in t.get("podtacke") or []))


def otisak_clana(c: dict) -> tuple:
    """Ono što čini tekst člana: naslov, stavovi, tačke i podtačke (bez glave i identifikatora)."""
    return (_n(c.get("naslov")), tuple((_n(s["tekst"]), tuple(_tacka(t) for t in s["tacke"]), *([_n(s["nastavak"])] if s.get("nastavak") else [])) for s in c["stavovi"]))


def uporedi(stari: dict, novi: dict) -> dict[str, list[str]]:
    """id-jevi članova po vrsti promene između dva `clanovi.json`."""
    a = {c["id"]: otisak_clana(c) for c in stari["clanovi"]}
    b = {c["id"]: otisak_clana(c) for c in novi["clanovi"]}
    return {"izmenjen": [i for i in a if i in b and a[i] != b[i]],
            "brisan": [i for i in a if i not in b],
            "dodat": [i for i in b if i not in a]}


def dopuni(ist: dict | None, stari: dict, novi: dict, vremenska_linija: list[dict]) -> dict:
    """Istorija posle prelaska `stari` → `novi` (dva `clanovi.json` istog akta).
    `vremenska_linija`: [{"verzija", "vazi_od"}] od stare do nove verzije, uključujući i verzije
    između njih čiji tekst nemamo; datumi mogu biti null."""
    s, n = stari["verzija"], novi["verzija"]
    if vremenska_linija[0]["verzija"] != s or vremenska_linija[-1]["verzija"] != n or len(vremenska_linija) < 2:
        raise ValueError(f"vremenska linija {vremenska_linija} ne ide od {s} do {n}")
    ist = json.loads(json.dumps(ist)) if ist else {
        "akt": novi["akt"], "verzije": [{**vremenska_linija[0], "vazi_do": None}], "clanovi": []}
    if ist["verzije"][-1]["verzija"] != s:
        raise ValueError(f"istorija se završava verzijom {ist['verzije'][-1]['verzija']}, a stari tekst je {s}")
    for i, v in enumerate(vremenska_linija[1:], 1):
        ist["verzije"][-1]["vazi_do"] = v["vazi_od"]
        nova = {"verzija": v["verzija"], "vazi_od": v["vazi_od"], "vazi_do": None}
        if i < len(vremenska_linija) - 1:
            nova["preuzeta"] = False
        ist["verzije"].append(nova)
    razlika = uporedi(stari, novi)
    po_id = {c["id"]: c for c in stari["clanovi"]}
    stara_v = next(v for v in ist["verzije"] if v["verzija"] == s)
    for promena in ("izmenjen", "brisan"):
        for i in razlika[promena]:
            ist["clanovi"].append({"id": i, "promena": promena, "verzija": s, "vazi_od": stara_v["vazi_od"],
                                   "vazi_do": stara_v["vazi_do"], "zamenila": n, "clan": po_id[i]})
    for i in razlika["dodat"]:
        ist["clanovi"].append({"id": i, "promena": "dodat", "zamenila": n, "vazi_od": ist["verzije"][-1]["vazi_od"]})
    return ist


def uskladi_iznose(ist: dict | None, stari: dict, novi: dict, broj: str, stari_od: str | None, novi_od: str | None,
                   tekst_od: dict[str, str] | None = None) -> dict:
    """Istorija kad su usklađeni iznosi (broj glasnika `broj`) promenili tekst, a verzija akta je ostala ista: PIS
    takav broj ne dodaje među izmene akta. Raniji tekst dobija oznaku „92/2023, iznosi pre 134/2026“.
    `tekst_od`: id člana → dan od kog njegov raniji tekst najkasnije važi, kad početak verzije nije poznat."""
    v = novi["verzija"]
    if stari["verzija"] != v:
        raise ValueError(f"verzija je promenjena ({stari['verzija']} → {v}): to je nova verzija, a ne usklađivanje")
    oznaka = f"{v}, iznosi pre {broj}"
    if ist:
        ist = json.loads(json.dumps(ist))
        stari_od = ist["verzije"][-1]["vazi_od"]
        for x in ist["verzije"] + ist["clanovi"]:
            for k in ("verzija", "zamenila"):
                if x.get(k) == v:
                    x[k] = oznaka
    ist = dopuni(ist, {**stari, "verzija": oznaka}, novi, [{"verzija": oznaka, "vazi_od": stari_od}, {"verzija": v, "vazi_od": novi_od}])
    for c in ist["clanovi"]:
        if c.get("verzija") == oznaka and c["vazi_od"] is None and (od := (tekst_od or {}).get(c["id"])):
            c["tekst_od"] = od
    return ist


def ucitaj(dst: Path) -> dict | None:
    p = dst / IME
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def upisi(dst: Path, ist: dict) -> None:
    (dst / IME).write_text(json.dumps(ist, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def proveri(ist: dict, clanovi: dict) -> list[str]:
    """Greške u istoriji akta prema važećem `clanovi.json` (poziva `proveri_korpus.py`)."""
    g = []
    if ist.get("akt") != clanovi.get("akt"):
        g.append(f"akt {ist.get('akt')} != {clanovi.get('akt')}")
    v = ist["verzije"]
    if v[-1]["verzija"] != clanovi.get("verzija"):
        g.append(f"poslednja verzija {v[-1]['verzija']} != clanovi.json {clanovi.get('verzija')}")
    if v[-1]["vazi_do"] is not None:
        g.append("poslednja verzija ima vazi_do")
    if len({x["verzija"] for x in v}) != len(v):
        g.append("ponovljena verzija")
    for a, b in zip(v, v[1:]):
        if a["vazi_do"] != b["vazi_od"]:
            g.append(f"{a['verzija']} važi do {a['vazi_do']}, a {b['verzija']} od {b['vazi_od']}")
        if a["vazi_od"] and b["vazi_od"] and a["vazi_od"] > b["vazi_od"]:
            g.append(f"{b['verzija']} važi pre {a['verzija']}")
    poznate = {x["verzija"]: x for x in v}
    for c in ist["clanovi"]:
        if not c["id"].startswith(ist["akt"] + "/"):
            g.append(f"{c['id']} ne pripada aktu")
        if c["zamenila"] not in poznate:
            g.append(f"{c['id']}: nepoznata verzija {c['zamenila']}")
        if c["promena"] == "dodat":
            continue
        if c["clan"]["id"] != c["id"] or c["verzija"] not in poznate:
            g.append(f"{c['id']}: pogrešan id člana ili verzija {c.get('verzija')}")
        elif (c["vazi_od"], c["vazi_do"]) != (poznate[c["verzija"]]["vazi_od"], poznate[c["verzija"]]["vazi_do"]):
            g.append(f"{c['id']}: interval se ne slaže sa verzijom {c['verzija']}")
        if c.get("tekst_od") and (c["vazi_od"] or (c["vazi_do"] and c["tekst_od"] >= c["vazi_do"])):
            g.append(f"{c['id']}: tekst_od {c['tekst_od']} uz interval {c['vazi_od']}–{c['vazi_do']}")
    return g


def verzije_odredaba(ist: dict, novi: dict) -> tuple[dict[str, list[dict]], dict[str, dict]]:
    """Za indeks: (ranije, vazece).

    ranije: id stava ili tačke → [{verzija, vazi_od, vazi_do, tekst, tacno, nema_od}] za svaki raniji tekst;
    `nema_od` je dan od kog tog stava ili tačke pouzdano nema u aktu (inače null). Kasniji je od `vazi_do`
    ako je između bila verzija čiji tekst nemamo.
    vazece: id člana → {"vazi_od", "tacno"} za sadašnji tekst. `tacno` = 1 kad je tekst zaista počeo da
    važi tog dana (član je tada izmenjen ili dodat, bez nepoznate verzije između)."""
    v = ist["verzije"]
    redni = {x["verzija"]: i for i, x in enumerate(v)}

    def pocetak(id_: str, do: int) -> dict:
        """Od kada važi tekst člana koji je na snazi u verziji sa rednim brojem `do`."""
        promene = [redni[c["zamenila"]] for c in ist["clanovi"] if c["id"] == id_ and redni[c["zamenila"]] <= do]
        if not promene:
            return {"vazi_od": v[0]["vazi_od"], "tacno": 0}
        i = max(promene)
        return {"vazi_od": v[i]["vazi_od"], "tacno": int(v[i - 1].get("preuzeta", True) and v[i]["vazi_od"] is not None)}

    def delovi(clan: dict | None) -> set[str]:
        return {i for s in (clan or {"stavovi": []})["stavovi"] for i in [s["id"], *(t["id"] for t in s["tacke"])]}

    novi_po_id = {c["id"]: c for c in novi["clanovi"]}

    def zamena(k: int) -> dict | None:
        """Član iz verzije koja je zamenila zapis `k`: njegov sledeći raniji tekst ili važeći tekst."""
        c = ist["clanovi"][k]
        if c["promena"] == "brisan":
            return None
        return next((x["clan"] for x in ist["clanovi"][k + 1:] if x["id"] == c["id"] and "clan" in x), novi_po_id.get(c["id"]))

    ranije: dict[str, list[dict]] = {}
    for k, c in enumerate(ist["clanovi"]):
        if c["promena"] == "dodat":
            continue
        p = pocetak(c["id"], redni[c["verzija"]])
        red = {"verzija": c["verzija"], "vazi_od": p["vazi_od"] or c.get("tekst_od"), "vazi_do": c["vazi_do"], "tacno": p["tacno"]}
        ostaje, prestaje = delovi(zamena(k)), v[redni[c["zamenila"]]]["vazi_od"]
        for s in c["clan"]["stavovi"]:
            ranije.setdefault(s["id"], []).append(
                {**red, "nema_od": None if s["id"] in ostaje else prestaje, "tekst": "\n".join(delovi_stava(s))})
            for t in s["tacke"]:
                ranije.setdefault(t["id"], []).append(
                    {**red, "nema_od": None if t["id"] in ostaje else prestaje, "tekst": t["tekst"]})
    promenjeni = {c["id"] for c in ist["clanovi"]}
    vazece = {c["id"]: (pocetak(c["id"], len(v) - 1) if c["id"] in promenjeni
                        else {"vazi_od": v[0]["vazi_od"], "tacno": 0}) for c in novi["clanovi"]}
    return ranije, vazece
