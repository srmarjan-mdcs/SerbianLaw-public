#!/usr/bin/env python3
"""Struktura podzakonskih akata koji nemaju članove (odluke, naredbe, rešenja, uputstva, obaveštenja).

Osnovna jedinica takvog akta je u polju `jedinica`, a njen broj u `broj`; ostatak zapisa je isti kao kod člana:
  * `tacka`    „1. …“, „2. …“         → <akt>/tac-1/st-1
                numeracija ispočetka posle svakog rimskog odeljka → <akt>/tac-II-1/st-1
  * `odeljak`  „I“, „II“ kao cela numeracija akta → <akt>/odl-II/st-1
  * `tekst`    tekst bez numeracije (i tekst ispred prve tačke) → <akt>/tekst/st-1
Upućivanje „tačka 2. stav 1.“ tako ima svoj stalan identifikator i nikad se ne prikazuje kao „član 2“.
"""
from __future__ import annotations

import re

PREFIKS = {"tacka": "tac-", "odeljak": "odl-"}
MAX_PRESKOK = 3  # brisane tačke: dozvoljen preskok u numeraciji
MAX_ZAGLAVLJE = 30  # glasnik je u zaglavlju, među prvim redovima

_TACKA = re.compile(r"^(\d{1,3}(?:[a-zčćđšž])?)\*?\.\*? ?(?![\d)])(\S.*)$")
_TACKA_SAMA = re.compile(r"^(\d{1,3}(?:[a-zčćđšž])?)\.$")
_TACKA_ZAGRADA = re.compile(r"^(\d{1,3})\) *(\S.*)$")
# umetnuta tačka bez tačke iza broja („5a Tekst“): samo odmah posle tačke 5
_TACKA_SLOVO = re.compile(r"^(\d{1,3}[a-zčćđšž])\*? ([A-ZČĆŠŽĐ„].*)$")
# akt čiji je tekst u PIS-u samo PDF: „NAPOMENA IZDAVAČA:“ / „PDF-ovi glasila u kojima su objavljeni …“, „ADR 2021 Vol I“
_SAMO_PDF = re.compile(r"^(?:NAPOMENA IZDAVAČA\s*:?\s*)?(?:PDF(?:-ovi)? glasila u koj.*)?$"
                       r"|^Dokument ne može biti prikazan\.?$|^(?:Pogledati prilog )?(?:AD[RN]|RID)?[-_ ]*(?:20\d\d)?[-_ ]*(?:Vol(?:ume)?|Tom)[-_ ]*[\dIVX]+$")
_STRANI_CLAN = re.compile(r"^Article \d+\.?$")  # tekst na engleskom: ne deli se na odredbe
_RIMSKI = re.compile(r"^([IVXLC]+)(?:\.|\b)\s*[-–]?\s*(.*)$")
_VREDNOST = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100}
_RIMSKI_ISPRAVAN = re.compile(r"^C{0,3}(?:XC|XL|L?X{0,3})(?:IX|IV|V?I{0,3})$")
# potpis: „05 broj 02-5035/2021“, „O. broj 19 …“, „O. br. 72“, „Br. 1/0-01-197/001“, „Broj I-1-47/2019“
_BROJ_AKTA = re.compile(r"^(?:\d{1,3}\s+|[A-ZČĆŠŽĐ]\.\s*)?(?:[Bb]roj|[Bb]r\.)\s*:?\s*[\w./∕\-– ]*\d[\w./∕\-– ]*(?:,?\s*U [A-ZČĆŠŽĐ].*)?$")
_DATUM = re.compile(r"^(?:U [A-ZČĆŠŽĐ][\w ]*,?\s*|Beograd,\s*)?(?:dana\s+)?\d{1,2}\.\s*[a-zčćšžđ]+\s+\d{4}\.?(?:\s*godine)?[.,]?$")


def rimski(s: str) -> int:
    """Vrednost rimskog broja; 0 ako zapis nije ispravan."""
    if not s or not _RIMSKI_ISPRAVAN.match(s):
        return 0
    v = [_VREDNOST[z] for z in s]
    return sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))


def _potpis(redovi: list[str]) -> int | None:
    """Indeks reda gde počinje potpisni blok: broj akta iza koga je datum, ili sam datum sa mestom."""
    for i, b in enumerate(redovi):
        if i and len(b) < 160 and _BROJ_AKTA.match(b):
            if "U " in b or any(_DATUM.match(x) for x in redovi[i + 1:i + 4]):
                return i
        if i and b.startswith(("U ", "Beograd,")) and _DATUM.match(b):
            return i
    return None


def _rimski_red(b: str) -> tuple[int, str, str] | None:
    m = _RIMSKI.match(b)
    if not m or not (v := rimski(m.group(1))):
        return None
    # „I UVODNE ODREDBE“, „II. Mere“, „I“; ne „I pored toga …“ (veznik na početku rečenice)
    ostatak = m.group(2)
    if ostatak and not ostatak[0].isupper() and not ostatak[0].isdigit():
        return None
    return v, m.group(1), ostatak


def _tacke(redovi: list[str], odeljci: dict[int, tuple[int, str, str]], obrasci=(_TACKA, _TACKA_SAMA)
           ) -> tuple[list[tuple[int, str, str]], int]:
    """([(red, broj, tekst)], broj nejasnih mesta) za tačke najvišeg nivoa: numeracija raste, a ispočetka
    kreće samo posle odeljka. Novo „1.“ usred tačke otvara unutrašnji spisak, koji traje dok mu
    brojevi idu redom; broj koji nastavlja i spisak i tačke pripada spisku samo ako je odmah iza njega."""
    out, poslednji, nov = [], 0, True
    spisak, red_spiska, nejasno = 0, -1, 0
    for i, b in enumerate(redovi):
        if i in odeljci:
            nov, spisak = True, 0
            continue
        m = next((x for o in obrasci if (x := o.match(b))), None)
        if m is None and (m := _TACKA_SLOVO.match(b)) and (spisak or int(m.group(1)[:-1]) != poslednji):
            m = None
        if m is None:
            continue
        broj, tekst = m.group(1), (m.group(2) if m.re.groups > 1 else "")
        n = int(re.match(r"\d+", broj).group())
        umetnuta = broj != str(n) and n == poslednji and not spisak  # „3a.“ posle „3.“
        nastavlja = bool(out) and poslednji < n <= poslednji + MAX_PRESKOK
        if n == 1 and not nov:
            spisak, red_spiska = 1, i
        elif spisak and n == spisak + 1 and (not nastavlja or red_spiska == i - 1 or n != poslednji + 1):
            nejasno += n == poslednji + 1
            spisak, red_spiska = n, i
        elif (nov and n == 1) or umetnuta or (nastavlja and (not spisak or n == poslednji + 1)):
            out.append((i, broj, tekst))
            poslednji, nov, spisak = n, False, 0
    return out, nejasno


def _odeljci(redovi: list[str]) -> dict[int, tuple[int, str, str]]:
    out, poslednji = {}, 0
    for i, b in enumerate(redovi):
        r = _rimski_red(b)
        if r and (r[0] == 1 and not poslednji or poslednji and poslednji < r[0] <= poslednji + MAX_PRESKOK):
            out[i] = r
            poslednji = r[0]
    return out


def _naslov(b: str) -> bool:
    return len(b) < 150 and not b.rstrip("* ").endswith((".", ",", ";", ":", "!", "?", "–", "-"))


def _stavovi(redovi: list[str], tacka_re, podtacka_re) -> list[dict]:
    out: list[dict] = []
    for b in redovi:
        if podtacka_re.match(b) and out and out[-1]["tacke"]:
            t = out[-1]["tacke"][-1]
            if isinstance(t, str):
                t = out[-1]["tacke"][-1] = {"tekst": t, "podtacke": []}
            t["podtacke"].append(b)
        elif tacka_re.match(b) and out:
            out[-1]["tacke"].append(b)
        else:
            out.append({"tekst": b, "tacke": []})
    return out


def podeli(redovi: list[str], tacka_re, podtacka_re, je_glasnik) -> dict:
    """`redovi`: latinični pasusi bez redakcijskih napomena. Diže StopIteration ako akt nema tekst
    (npr. objavljen je samo kao PDF)."""
    glasnik = next((i for i, b in enumerate(redovi[:MAX_ZAGLAVLJE]) if je_glasnik(b)), None)
    if glasnik is None:  # bez zaglavlja: uvod je sve do prve numerisane odredbe
        pocetak = next((i for i, b in enumerate(redovi) if _TACKA.match(b) or _rimski_red(b)), 0)
    else:
        pocetak = glasnik + 1
    uvod, telo = redovi[:pocetak], redovi[pocetak:]
    prilog: list[str] = []
    if (p := _potpis(telo)) is not None:
        telo, prilog = telo[:p], telo[p:]
    if all(_SAMO_PDF.match(b) or je_glasnik(b) for b in telo):
        raise StopIteration

    strani = any(_STRANI_CLAN.match(b) for b in telo)
    odeljci = {} if strani else _odeljci(telo)
    tacke, nejasno = ([], 0) if strani else _tacke(telo, odeljci)
    if not odeljci and not tacke and _TACKA_ZAGRADA.match(telo[0]):  # „1) …“, „2) …“ kao osnovna numeracija
        tacke, nejasno = _tacke(telo, {}, (_TACKA_ZAGRADA,))
    # „I“, „II“ sami u redu (ili sa celom rečenicom) su odredbe; sa naslovom su odeljci oko tačaka
    prazni = sum(not o[2] for o in odeljci.values())
    recenice = sum(not _naslov(o[2]) for o in odeljci.values() if o[2])
    pre_odeljka = bool(tacke) and bool(odeljci) and tacke[0][0] < min(odeljci)
    ispod_naslova = sum(1 for i, o in odeljci.items()
                        if not o[2] and i + 1 < len(telo) and telo[i + 1].isupper())
    if odeljci and not pre_odeljka and (not tacke or prazni - ispod_naslova + recenice > len(odeljci) / 2):
        jedinica = "odeljak"
        granice = [(i, o[1], o[2], None) for i, o in sorted(odeljci.items())]
    else:
        jedinica = "tacka"
        ispocetka = len({b for _, b, _ in tacke}) != len(tacke)
        granice = []
        for i, b, t in tacke:
            glava = max((j for j in odeljci if j < i), default=None)
            broj = f"{odeljci[glava][1]}-{b}" if ispocetka and glava is not None else b
            granice.append((i, broj, t, glava))
    if not granice:
        return {"uvod": uvod, "prilog": prilog, "nejasno": 0, "clanovi": [
            {"broj": "tekst", "naslov": None, "jedinica": "tekst", "stavovi": _stavovi(telo, tacka_re, podtacka_re)}]}

    clanovi: list[dict] = []
    pre = telo[:granice[0][0]]
    naslov = None

    def odvoji(redovi: list[str], od: int, poslednja: bool) -> tuple[list[str], str | None, dict[int, str]]:
        """Izdvaja naslove odeljaka i naslov sledeće jedinice sa kraja tela."""
        glave: dict[int, str] = {}
        ostaje = []
        j = 0
        while j < len(redovi):
            if jedinica == "tacka" and od + j in odeljci and not poslednja:
                g = redovi[j]
                if not odeljci[od + j][2] and j + 1 < len(redovi) and _naslov(redovi[j + 1]):
                    g += " " + redovi[j + 1]
                    j += 1
                glave[od + j] = g
            else:
                ostaje.append(redovi[j])
            j += 1
        nas = None
        if not poslednja and ostaje and _naslov(ostaje[-1]) and not tacka_re.match(ostaje[-1]) \
                and (len(ostaje) == 1 or ostaje[-2].rstrip("* ").endswith((".", ";", ":"))):
            nas = ostaje.pop()
        return ostaje, nas, glave

    pre, naslov, glave = odvoji(pre, 0, False)
    glava = " – ".join(glave[g] for g in sorted(glave)) or None  # više naslova zaredom: nijedan se ne gubi
    if pre:
        clanovi.append({"broj": "tekst", "naslov": None, "jedinica": "tekst",
                        "stavovi": _stavovi(pre, tacka_re, podtacka_re)})
    for n, (i, broj, tekst, _) in enumerate(granice):
        poslednja = n + 1 == len(granice)
        kraj = len(telo) if poslednja else granice[n + 1][0]
        ostaje, sledeci, glave = odvoji(telo[i + 1:kraj], i + 1, poslednja)
        if sledeci is not None and not tekst and not ostaje:  # jedini tekst jedinice nije naslov sledeće
            ostaje, sledeci = [sledeci], None
        if naslov is None and tekst and ostaje and _naslov(tekst):  # „2. PREGLED JAVNIH POLITIKA“
            naslov, tekst = tekst, ""
        clanovi.append({"broj": broj, "naslov": naslov, "jedinica": jedinica, "glava": glava,
                        "stavovi": _stavovi(([tekst] if tekst else []) + ostaje, tacka_re, podtacka_re)})
        naslov = sledeci
        if glave:
            glava = " – ".join(glave[g] for g in sorted(glave))
    return {"uvod": uvod, "prilog": prilog, "nejasno": nejasno if jedinica == "tacka" else 0, "clanovi": clanovi}


def id_jedinice(akt: str, c: dict) -> str:
    return f"{akt}/tekst" if c["jedinica"] == "tekst" else f"{akt}/{PREFIKS[c['jedinica']]}{c['broj']}"


def naziv_jedinice(c: dict) -> str:
    """„Član 5“, „Tačka 5“, „Odeljak II, tačka 1“, „Odeljak II“, „Tekst akta“."""
    j, b = c.get("jedinica"), c["broj"]
    if "ponavljanje" in c:
        osnovni = naziv_jedinice({k: v for k, v in c.items() if k != "ponavljanje"})
        return f"{osnovni} ({c['ponavljanje']}. pojavljivanje u tekstu)"
    if j == "tekst":
        return "Tekst akta"
    if j == "odeljak":
        return f"Odeljak {b}"
    if j == "tacka":
        odeljak, _, tacka = b.rpartition("-")
        return f"Odeljak {odeljak}, tačka {tacka}" if odeljak else f"Tačka {b}"
    return f"Član {b}"


def ponavljanje_iz_id(odredba_id: str) -> int | None:
    """Redni broj pojavljivanja iz id-a odredbe („akt/cl-4-p2/st-1“ → 2; None za prvo)."""
    m = re.search(r"/(?:cl|tac|odl)-[^/]+-p(\d+)(?:/|$)", odredba_id)
    return int(m.group(1)) if m else None


def jedinica_iz_id(odredba_id: str) -> str | None:
    """Jedinica iz identifikatora odredbe (None za član)."""
    deo = odredba_id.split("/")[1] if "/" in odredba_id else ""
    if deo == "tekst":
        return "tekst"
    return next((j for j, p in PREFIKS.items() if deo.startswith(p)), None)
