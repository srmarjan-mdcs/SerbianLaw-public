#!/usr/bin/env python3
"""Pretvara tekst propisa iz PIS-a (`izvorni.txt`) u strukturirane fajlove.

Upotreba:
    python3 alati/ingest.py <izvorni.txt> <izlazni_direktorijum>
    python3 alati/ingest.py --sve propisi      # svi akti, u više procesa (provera u CI)

Ulaz je `izvorni.txt` koji pravi `alati/izvori/pis_tekst.py`: prečišćen tekst
iz Pravno-informacionog sistema RS, jedan pasus po liniji, na ćirilici.
Tekst se transliteriše u latinicu, pa se izdvajaju struktura (deo/glava/
odeljak), članovi, stavovi i tačke, kao i „odredbe koje nisu unete u
prečišćen tekst“ (samostalni članovi zakona o izmenama).

Izlaz:
    tekst.md     – čitljiv Markdown sa hijerarhijom (deo/glava/odeljak/član)
    clanovi.json – mašinski čitljiva lista članova sa stavovima i tačkama

Skript je deterministički: isti ulaz uvek daje isti izlaz, pa se
promene u novoj verziji propisa vide kao čist git diff.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent / "izvori"), str(Path(__file__).resolve().parent)]
import bez_clanova  # noqa: E402
from pis import latinica  # noqa: E402

CLAN_RE = re.compile(r"^Član (\d+(?:lj|nj|dž|[a-zčćđšž])?)\.?$")
# PIS izmenjene članove označava zvezdicom („Član 28.*“); zvezdica nije deo broja
CLAN_ZVEZDICA_RE = re.compile(r"^(Član \d+(?:lj|nj|dž|[a-zčćđšž])?\.?)\*+$")
# oštećeno zaglavlje u izvoru: „Član 10 .“, „Član11.“, „Član. 24.“, „Člana 28.“, „Člai 36“, „Član 19..“, „Član 49./p>“,
# „Član 3.1“ (oznaka fusnote); prihvata se samo kad je to sledeći broj člana
CLAN_OSTECEN_RE = re.compile(r"^[Čč]la[a-zčćđšž]{1,2}\.?\s*(\d+)\s*(lj|nj|dž|[a-zčćđšž])?\s*(?:\.{1,2}|\.\d|\./p>)?$")
# zaglavlje spojeno sa prvim stavom („Član 63. Stavljanje u promet …“); deli se samo kad je
# broj tačno sledeći, da se upućivanje („Član 5. Zakona o …“) ne bi uzelo za zaglavlje
CLAN_SPOJEN_RE = re.compile(
    r"^Član (\d+)\. +((?!(?:Zakon|Ustav|Uredb|Pravilnik|Odluk|Konvencij|Sporazum|Ugovor|Protokol|Statut)\w*)[A-ZČĆŠŽĐ].*)$")
DEO_RE = re.compile(r"^(Prvi|Drugi|Treći|Četvrti|Peti|Šesti|Sedmi|Osmi|Deveti|Deseti|(?:Jeda|Dva|Tri|Četr|Pet|Šes|Sedam|Osam|Deve)naesti) deo$", re.I)
# ispisana oznaka nivoa, sa nazivom u istom ili sledećem redu: „Glava četvrta“ / „ŽALBA“,
# „DEO SEDMI POSEBNI POSTUPCI“, „Odeljak 3a“, „Pododeljak 1 Opšte odredbe i postupak“
_REDNI = (r"(?:prv|drug|treć|četvrt|pet|šest|sedm|osm|devet|deset|jedanaest|dvanaest|trinaest|četrnaest|petnaest|"
          r"šesnaest|sedamnaest|osamnaest|devetnaest|dvadeset|dvadeset [a-zčćžšđ]+)[iao]")
OZNAKA_NIVOA_RE = re.compile(rf"^(deo|glava|odeljak|pododeljak) (?:{_REDNI}|[ivxlc]+[a-z]?|\d+[a-z]?)\b\.?(?P<naziv>.*)$", re.I)
GLAVA_RE = re.compile(r"^([IVXLC]+[a-z]?)\.? +([A-ZČĆŠŽĐ].*)$")
ODELJAK_RE = re.compile(r"^(\d+)\. +(\S.*)$")
PODODELJAK_RE = re.compile(r"^([a-zа-я])\) +(\S.*)$")
TACKA_RE = re.compile(r"^(\d+[a-z]?)[\.\)] +\S")
PODTACKA_RE = re.compile(r"^(?:\(\d+\)|[a-zа-я]\)) +\S")
# „ODREDBE KOJE NISU UNETE U PREČIŠĆEN TEKST ZAKONA“: naslov celog dela
NEUNETE_RE = re.compile(r"^ODREDBE KOJE NISU UNETE U .*PREČIŠĆEN TEKST", re.I)
# „Zakon o izmenama …: „Službeni glasnik RS“, broj 47/2026-3“: početak samostalnih članova jednog zakona
# (i „Zakona o …“, navodnik “, „Službeni list SFRJ“/„Službeni glasnik SRS“ i bez „broj“, npr. „…: „Službeni glasnik RS”, 62/2023-29“)
SAMOSTALNI_RE = re.compile(r'^(?P<naziv>(?:Zakono?|Zakona|Zakonik|Ustavni zakon|Akt|Uredba|Pravilni+k|Odluka|Poslovnik|Uputstvo|Naredba|Statut|Izmen[ae] i dopun[ae]|Izmene|Dopune|(?:Poseban )?[Kk]olektivni ugovor|Aneks)\b[^:]*):'
                           r'\s*[„"“]?Službeni (?:glasnik (?:RS|SRS)|list (?:SRJ|SCG|SFRJ|FNRJ))[“”"]?,?\s*(?:(?:broj|br\.)\s*)?(?P<broj>\d+/\d{4})(?:-\d+)?(?P<jos>(?:(?:,| i) \d+/\d{4}(?:-\d+)?(?: \(?ispravka\)?)?)*)')
# ostatak linije posle naslova „ODREDBE KOJE NISU UNETE …“ (naslov i prvi zakon ponekad su u istom pasusu)
NEUNETE_OSTATAK_RE = re.compile(r'^[\s"“”„]*(?:[A-ZČĆŠŽĐ]+[\s"“”„]+)*')
# zaglavlje prečišćenog teksta: „Službeni glasnik RS“, br. 98 od 10. novembra 2006, 115 od …
# Ostala glasila: „Službeni glasnik RS – Međunarodni ugovori“, „Službeni list SRJ/SCG/SFRJ/FNRJ“, „Službeni glasnik SRS“.
GLASNIK_RE = re.compile(r'^[„"“*]?Službeni (?:glasnik (?:RS(?:\s*[–-]\s*Međunarodni ugovori)?|SRS)|list (?:SRJ|SCG|SFRJ|FNRJ))'
                        r'[“”"]?,?\s*(?:(?:br\.|broj)\s*)?(.*)$')
# redakcijska napomena PIS-a umesto brisane odredbe, npr. „Brisan je raniji stav 4. (vidi član 4. Zakona - 99/2011-3)“
# i „Prestali su da važe (vidi član 278. Zakona - 95/2018-267)“, „(Vidi …)“, „(vidičlan …)“
# (zagrada ponekad nije zatvorena: „Prestao je da važi (vidi član 100. Zakona - 101/2005-91“)
NAPOMENA_RE = re.compile(r"^(?:Brisan[aoei]?|Presta(?:o|la|lo|li|le)) (?:je|su)\b.*\([Vv]idi\s*[^()]*\)?\.?$")
# napomena izdavača PIS-a („NAPOMENA IZDAVAČA: Prestao je da važi stav 1. …“, ponekad sa oznakom fusnote „1NAPOMENA…“)
NAPOMENA_IZDAVACA_RE = re.compile(r"^\d*\**\s*NAPOMENA IZDAVAČA\s*:")
# napomena spojena sa naslovom sledećeg člana: „Brisan je (vidi član 45. Zakona - 24/2018-95)Pravo na …“
# fusnota PIS-a o izmeni („**Službeni glasnik RS, broj 24/2018“, „*6Službeni …“) na kraju člana; ispred sledećeg
# člana ne sme postati njegov naslov
FUSNOTA_GLASNIK_RE = re.compile(r"^(?:\*+\d*\s*|\d{1,2}(?=\S))[„\"“]?Službeni\b[^*]*$")
NAPOMENA_SPOJENA_RE = re.compile(r"^((?:Brisan[aoei]?|Presta(?:o|la|lo|li|le)) (?:je|su)\b[^()]*\([Vv]idi[^()]*\)\.?)\s*([A-ZČĆŠŽĐ].*)$")
# oznaka opsega članova ispred napomene („Čl. 153-177đ“, „Čl. 178. do 182.“, „Čl. 28. i 29.“):
# izdvaja se samo kad odmah iza nje sledi napomena
CLAN_OPSEG_RE = re.compile(r"^(?:Čl\.|Član)\s+\d+[a-zčćđšž]*\.?\s*(?:-|–|i|do)\s*\d+[a-zčćđšž]*\.?$")
GLASNIK_BROJ_RE = re.compile(r"(\d+) od \d+\.?\s*\w+ (\d{4})")  # tačka posle dana ponekad izostaje
GLASNIK_KRATKO_RE = re.compile(r"\b(\d+)/(\d{4})\b")
END_PUNCT = (".", ",", ";", ":", "!", "?", "–", "-")


_LAT_U_CIR = str.maketrans("ABCEHKMOPTXYacejopxy", "АВСЕНКМОРТХУасејорху")
_CIR_RE = re.compile(r"[а-шђјљњћџА-ШЂЈЉЊЋЏ]")
_LAT_RE = re.compile(r"[A-Za-z]")
_RIMSKI_RE = re.compile(r"^[IVXLCХ]+[a-zа]?$")


def popravi_mesovito_pismo(text: str) -> str:
    """PIS ponegde u ćiriličnoj reči ima latinično slovo istog izgleda
    („Cудска“, „OСНОВНЕ“) ili ćirilično Х u rimskom broju („ХII“). Bez ispravke
    transliteracija daje „Cudska“ umesto „Sudska“."""
    def rec(m: re.Match) -> str:
        w = m.group(0)
        if not (_CIR_RE.search(w) and _LAT_RE.search(w)) and "Х" not in w:
            return w
        if _RIMSKI_RE.match(w):
            return w.replace("Х", "X").replace("а", "a")
        return w.translate(_LAT_U_CIR) if _CIR_RE.search(w) and _LAT_RE.search(w) else w
    return re.sub(r"\w+", rec, text)


_VELIKO = "A-ZČĆŠŽĐ"
_DIGRAF_RE = re.compile(rf"(?<=[{_VELIKO}])(Lj|Nj|Dž)|(Lj|Nj|Dž)(?=[{_VELIKO}])")


def u_latinicu(text: str) -> str:
    """Ćirilica → latinica; Љ/Њ/Џ u rečima pisanim velikim slovima daju LJ/NJ/DŽ."""
    return _DIGRAF_RE.sub(lambda m: m.group(0).upper(), latinica(popravi_mesovito_pismo(text)))


# mesto izdvojene redakcijske napomene: telo člana se ne nastavlja preko nje unazad (naslov
# sledećeg člana ne postaje stav člana koji je prestao da važi, a tabela ispred napomene ne
# postaje naslov), u stavove se ne upisuje; član koji ima samo napomenu ostaje bez stavova
NAPOMENA_MESTO = "\x00napomena"


def is_heading_candidate(block: str) -> bool:
    if block == NAPOMENA_MESTO:
        return False
    # zvezdica na kraju je PIS oznaka izmene („…uređuje se:*“), ne kraj naslova
    return len(block) < 200 and not block.rstrip().rstrip("*").rstrip().endswith(END_PUNCT) and "\n" not in block


def split_glasnik(s: str) -> list[str]:
    # „14 od 7. februara 2022“, a kao rezervu i kratak oblik „14/2022“
    nadjeni = GLASNIK_BROJ_RE.findall(s) or GLASNIK_KRATKO_RE.findall(s)
    return [f"{broj}/{godina}" for broj, godina in nadjeni]


# „Član 1. Predmet“, „ČLAN 2 – TRAJANJE“ (memorandumi, sporazumi): broj i naslov člana u istom redu
CLAN_SA_NASLOVOM_RE = re.compile(r"^(?:Član|ČLAN) (\d+)(?:\s*[.:–-]+\s*|\s+)([A-ZČĆŠŽĐ(].*)$")
CLAN_VERZAL_RE = re.compile(r"^ČLAN (\d+[a-zčćđšž]?)\s*\.?$")


def odvoji_naslove_clanova(blocks: list[str]) -> list[str]:
    """Akt u kome svako zaglavlje člana nosi i naslov: naslov prelazi u red ispred člana („Predmet“ / „Član 1.“).
    Samo ako drugih zaglavlja nema, a brojevi idu redom od 1."""
    if any(CLAN_RE.match(b) for b in blocks):
        return blocks
    if sum(1 for b in blocks if CLAN_VERZAL_RE.match(b)) > 1:  # „ČLAN 1.“ sam u redu
        return [f"Član {m.group(1)}." if (m := CLAN_VERZAL_RE.match(b)) else b for b in blocks]
    nadjeni = {i: m for i, b in enumerate(blocks) if (m := CLAN_SA_NASLOVOM_RE.match(b)) and is_heading_candidate(b)}
    if len(nadjeni) < 2 or [int(m.group(1)) for m in nadjeni.values()] != list(range(1, len(nadjeni) + 1)):
        return blocks
    return [x for i, b in enumerate(blocks)
            for x in ([nadjeni[i].group(2), f"Član {nadjeni[i].group(1)}."] if i in nadjeni else [b])]


def popravi_zaglavlja(blocks: list[str]) -> list[str]:
    """„Član N.*“ → „Član N.“; „Član N. Tekst…“ → „Član N.“ + „Tekst…“ kad je N sledeći broj člana."""
    blocks = odvoji_naslove_clanova(blocks)
    out: list[str] = []
    poslednji = 0
    prilog = False  # u tekstu člana počela je numeracija ispočetka (ugovor, konvencija): ne deli
    for b in blocks:
        m = CLAN_ZVEZDICA_RE.match(b)
        if m and CLAN_RE.match(m.group(1)).group(1) != str(poslednji):
            # „Član 8*“ odmah posle „Član 8.“ je oznaka fusnote u izvoru, ne novi član: ostaje tekst
            b = m.group(1)
        m = CLAN_OSTECEN_RE.match(b)
        if m and not prilog and not CLAN_RE.match(b):
            n = int(m.group(1))
            if (n == poslednji and n) if m.group(2) else (poslednji < n <= poslednji + 3):
                b = f"Član {n}{m.group(2) or ''}."
        m = CLAN_SPOJEN_RE.match(b)
        if m and not prilog:
            n = int(m.group(1))
            # sledeći broj (dozvoljen preskok brisanih članova, a prvi član samo kao „Član 1.“);
            # posle broja mora biti stav (rečenica), ne naslov člana ugovora („Član 2. Definicije“)
            sledeci = (n == 1) if poslednji == 0 else (poslednji < n <= poslednji + 5)
            if sledeci and len(m.group(2)) > 60 and m.group(2).rstrip().rstrip("*").endswith((".", ";", ":", ")")):
                out += [f"Član {m.group(1)}.", m.group(2)]
                poslednji = n
                continue
            if n <= poslednji:
                prilog = True
        m = CLAN_RE.match(b)
        if m:
            cifre = re.match(r"\d+", m.group(1)).group(0)
            if m.group(1) == cifre:  # „Član 5a.“ ne pomera redosled
                poslednji = int(cifre)
                prilog = False
        out.append(b)
    return out


# Potpisni blok na kraju podzakonskog akta („Broj 110-00-…“ / „U Beogradu, 23. decembra 2025. godine“ /
# „Ministar,“ / „Ime Prezime, s.r.“) i sve posle njega (prilozi, tabele, obrasci, šifarnici) nisu stavovi
# poslednjeg člana: idu u `prilozi`, bez numeracije stavova (citat „čl. 2 st. 19914“ ne bi bio tačan).
BROJ_AKTA_RE = re.compile(r"^(?:\d+\s+)?(?:Broj|Br\.|broj)\s*:?\s*[\w\-/. ]{1,60}$")
MESTO_DATUM_RE = re.compile(r"^U [A-ZČĆŠŽĐ][a-zčćšžđ]+(?: [A-ZČĆŠŽĐa-zčćšžđ]+)?,\s*\d{1,2}\.\s*[a-zčćšžđ]+\s+\d{4}\.?(?:\s+godine\.?)?,?$")


# prilog odmah posle završnog člana, bez potpisnog bloka (PIS često izostavlja potpis): „PRILOG 1“
PRILOG_RE = re.compile(r"^PRILOG(?:\s+(?:BR\.\s*)?[\dIVX]+)?\.?$")


def pocetak_potpisa(linije: list[str], prilog: bool = False) -> int | None:
    """Indeks reda gde počinje potpisni blok („Broj …“ pa „U Beogradu, <datum>“), ili None.
    `prilog`: i samostalan naslov „PRILOG 1“ (podzakonski akti, samo u poslednjem članu segmenta)."""
    for i, b in enumerate(linije):
        if MESTO_DATUM_RE.match(b):
            return i - 1 if i > 0 and BROJ_AKTA_RE.match(linije[i - 1]) else i
        if prilog and PRILOG_RE.match(b):
            return i
    return None


def primeni_naslove(hs: list[str], struktura: dict, spoji: bool = False) -> tuple[dict, str | None, list[int]]:
    """Naslovi ispred člana → (nova struktura, naslov člana, indeksi redova koje je potisnuo kasniji
    naslov istog nivoa). `spoji`: naslovi istog nivoa ispred istog člana se nadovezuju. Potisnuti red bi nestao iz akta, pa ga `parse` ostavlja prethodnom članu."""
    struktura = dict(struktura)
    odakle: dict[str, list[int]] = {}
    izgubljeni: list[int] = []

    def upisi(redovi: list[int], **nivoi) -> None:
        if spoji:  # nenumerisan naslov iznad oznake višeg nivoa („ZAKLJUČENJE UGOVORA“ / „I SAGLASNOST VOLJA“)
            glavni = next(n for n, v in nivoi.items() if v is not None)
            for nivo in [n for n, v in nivoi.items() if v is None and n in odakle]:
                nivoi[glavni] = f"{struktura[nivo]} – {nivoi[glavni]}"
                redovi = odakle.pop(nivo) + redovi
        for nivo, v in nivoi.items():
            if spoji and v is not None and nivo in odakle:  # dva naslova istog nivoa ispred istog člana
                struktura[nivo] += f" – {v}"
                odakle[nivo] += redovi
                continue
            izgubljeni.extend(odakle.pop(nivo, []))
            struktura[nivo] = v
            if v is not None:
                odakle[nivo] = redovi

    def rimski_odeljak() -> bool:
        return bool(OZNAKA_NIVOA_RE.match(struktura.get("glava") or "") and GLAVA_RE.match(struktura.get("odeljak") or ""))

    # poslednji naslov koji nije strukturni je naslov člana
    naslov = None
    kraj = len(hs)
    if not (DEO_RE.match(hs[-1]) or GLAVA_RE.match(hs[-1]) or ODELJAK_RE.match(hs[-1])
            or PODODELJAK_RE.match(hs[-1]) or hs[-1].isupper()):
        naslov = hs[-1]
        kraj -= 1
    h = 0
    while h < kraj:
        x = hs[h]
        if DEO_RE.match(x):
            naziv = hs[h + 1] if h + 1 < kraj and hs[h + 1].isupper() else None
            x = x.capitalize()  # „PRVI DEO“ → „Prvi deo“
            upisi([h, h + 1] if naziv else [h], deo=f"{x}: {naziv}" if naziv else x, glava=None, odeljak=None, pododeljak=None)
            h += 2 if naziv else 1
            continue
        m = OZNAKA_NIVOA_RE.match(x)
        if m and (nivo := m.group(1).lower()):
            naziv = m.group("naziv").strip(" .:–-")
            sledeci = hs[h + 1] if not naziv and h + 1 < kraj and not (
                OZNAKA_NIVOA_RE.match(hs[h + 1]) or GLAVA_RE.match(hs[h + 1]) or ODELJAK_RE.match(hs[h + 1])) else None
            nivoi = ("deo", "glava", "odeljak", "pododeljak")
            upisi([h, h + 1] if sledeci else [h], **{nivo: f"{x}: {sledeci}" if sledeci else x},
                  **{n: None for n in nivoi[nivoi.index(nivo) + 1:]})
            h += 2 if sledeci else 1
            continue
        if GLAVA_RE.match(x) and x.split(maxsplit=1)[1].isupper():
            if OZNAKA_NIVOA_RE.match(struktura.get("glava") or ""):  # „Glava druga“ › „I. ZAKONSKI NASLEDNICI“
                upisi([h], odeljak=x, pododeljak=None)
            else:
                upisi([h], glava=x, odeljak=None, pododeljak=None)
        elif ODELJAK_RE.match(x):
            if rimski_odeljak():
                upisi([h], pododeljak=x)
            else:
                upisi([h], odeljak=x, pododeljak=None)
        elif PODODELJAK_RE.match(x):
            upisi([h], pododeljak=x)
        elif struktura.get("odeljak") and (ODELJAK_RE.match(struktura["odeljak"]) or rimski_odeljak()):
            # nenumerisana podgrupa unutar numerisanog odeljka (npr. "Visoki savet sudstva")
            upisi([h], pododeljak=x)
        else:
            upisi([h], odeljak=x, pododeljak=None)
        h += 1
    return struktura, naslov, sorted(izgubljeni)


# „2. Vanredni pravni lekovi“, „7.1.1. Sastav“, „a. Osnovne odredbe“, „g1) Utvrđivanje identiteta“ (ne „24) …“)
OZNAKA_NASLOVA_RE = re.compile(r"^(?:(?:\d+\.)+|[a-zčćžšđ]\d?[.)]) *\S")
# redakcijski red između članova: „***Službeni glasnik RS, broj 62/2023“, „*vidi Autentično tumačenje …“, „(Vidi Pravilnik …)“
REDAKCIJSKI_RED_RE = re.compile(r"^\d{1,2}[„\"“]?Službeni (?:glasnik|list)\b|^\*+\d*\s*(?:[„\"“]?Služb|[Vv]idi\b)|^\((?:[Vv]idi\b[^()]*|[Aa]utentično tumačenje|Odluka US)\)$")
MAX_NIZ_NASLOVA = 6  # deo, glava, odeljak, pododeljak (oznaka i naziv u dva reda) i naslov člana


def je_niz_naslova(redovi: list[str]) -> bool:
    """Naslovi, a ne tabela ili tačke člana („4) brisana je (vidi …)“, „24) Pomoć u slučaju smrti“, „132,00 dinara“)."""
    return len(redovi) <= MAX_NIZ_NASLOVA and all(
        x[0].isalpha() and not x[0].islower() or OZNAKA_NASLOVA_RE.match(x) for x in redovi)


def kraj_tabele(redovi: list[str]) -> int:
    """Broj početnih redova koji su ćelije tabele, a ne naslovi: poslednji red bez slova („3,282“), red
    malim slovom („teritorija Republike Srbije“) ili rimski broj odmah ispred sledećeg člana."""
    kraj = 0
    for k, x in enumerate(redovi):
        poslednji = k == len(redovi) - 1
        if not any(z.isalpha() for z in x) or (poslednji and _RIMSKI_RE.match(x)):
            kraj = k + 1
        elif x[0].islower() and not OZNAKA_NASLOVA_RE.match(x) and (not poslednji or (k and kraj == k)):
            kraj = k + 1
    return kraj


def odvoji_naslove(body: list[str], j: int, struktura: dict, napomene: list[dict], broj: str) -> tuple[list[str], list[str]]:
    """Telo člana i naslovi sledećeg člana (`body[j:]`). Duga tabela ili spisak na kraju člana takođe
    izgleda kao niz naslova: redovi koji ne bi našli mesto u strukturi ostaju u telu člana."""
    content, trailing = body[:j], []
    for b in body[j:]:
        if REDAKCIJSKI_RED_RE.match(b):
            napomene.append({"posle_clana": broj, "tekst": b})
        else:
            trailing.append(b)
    naslovi = [x for x in trailing if x != NAPOMENA_MESTO]
    if tabela := kraj_tabele(naslovi):
        content += naslovi[:tabela]
        naslovi = trailing = naslovi[tabela:]
    while naslovi:
        # struktura se menja za vreme obrade, pa se redovi proveravaju na kopiji
        izgubljeni = primeni_naslove(naslovi, struktura, spoji=je_niz_naslova(naslovi))[2]
        if not izgubljeni:
            break
        content += naslovi[:izgubljeni[-1] + 1]
        naslovi = trailing = naslovi[izgubljeni[-1] + 1:]
    return content, trailing


# --------------------------------------------------------------------------- stavovi člana

# odštampan broj stava: „(1) …“, „(21a) …“, „(3)* …“ (zvezdica je PIS oznaka izmene), „((3) …“ (greška u izvoru)
BROJ_STAVA_RE = re.compile(r"^\({1,2}(\d{1,3})([a-zčćđšž]?)\)\**(?=\s|[A-ZČĆŠŽĐ„])")
# „(2) brisan je (vidi član 21. Zakona – 62/2023-56).“, „St. (2)-(5) brisani su (vidi …)“
NAPOMENA_STAVA_RE = re.compile(
    r"^(?:\(\d+[a-zčćđšž]?\)|St(?:av|\.)?\s*\(\d+\)(?:\s*(?:-|–|,|i|do)\s*\(\d+\))*)\s*"
    r"(?:brisan[aoei]?|presta(?:o|la|lo|li|le)) (?:je|su)\b.*\([Vv]idi\s*[^()]*\)?\.?$", re.I)
# kazna u posebnom pasusu završava rečenicu prethodnog: „Ko … izazove paniku, / kazniće se zatvorom …“
KAZNA_RE = re.compile(r"^(?:(?:učinilac|izvršilac) )?(?:kazniće se|će se kazniti)\b")
ZVEZDICA_TACKE_RE = re.compile(r"^\d+[a-z]?[.)]\*+ +\S")  # „5)* odluku o uslovnoj osudi;“
CRTA_RE = re.compile(r"^[–—−-] *[^\W\d_]")
NASLOV_NIVOA_RE = re.compile(r"^(?:Odsek|Odeljak|Glava|Deo) (?:\d+|[IVXLC]+)\.?$", re.I)


def _dodaj_podtacku(stav: dict, red: str) -> None:
    t = stav["tacke"][-1]
    if isinstance(t, str):
        t = stav["tacke"][-1] = {"tekst": t, "podtacke": []}
    t["podtacke"].append(red)


def _nastavi(stav: dict, red: str) -> None:
    """Pasus bez svog broja koji pripada stavu: iza tačaka ide u `nastavak`, inače u `tekst`."""
    kljuc = "nastavak" if stav["tacke"] else "tekst"
    stav[kljuc] = f"{stav[kljuc]}\n{red}" if stav.get(kljuc) else red


def podeli_stavove(redovi: list[str], napomene: list[dict], broj_clana: str) -> list[dict]:
    """Stavovi jednog člana. Ako član ima odštampane brojeve stavova, važe oni; inače je svaki
    pasus koji nije tačka ili podtačka stav, osim kazne koja završava rečenicu prethodnog."""
    if any(BROJ_STAVA_RE.match(x) for x in redovi):
        tekst = [x for x in redovi if not NAPOMENA_STAVA_RE.match(x)]
        if tekst and BROJ_STAVA_RE.match(tekst[0]):
            napomene.extend({"posle_clana": broj_clana, "tekst": x} for x in redovi if NAPOMENA_STAVA_RE.match(x))
            return _numerisani_stavovi(tekst, napomene, broj_clana)
    stavovi: list[dict] = []
    for red in redovi:
        if PODTACKA_RE.match(red) and stavovi and stavovi[-1]["tacke"]:
            _dodaj_podtacku(stavovi[-1], red)
        elif TACKA_RE.match(red) and stavovi:
            stavovi[-1]["tacke"].append(red)
        elif KAZNA_RE.match(red) and stavovi and (stavovi[-1]["tacke"] or stavovi[-1]["tekst"].endswith(",")):
            _nastavi(stavovi[-1], red)
        else:
            stavovi.append({"tekst": red, "tacke": []})
    return stavovi


def _numerisani_stavovi(redovi: list[str], napomene: list[dict], broj_clana: str) -> list[dict]:
    """Stavovi po odštampanim brojevima. Broj se upisuje u `broj` samo kad nije redni broj stava.

    Pasusi bez broja pripadaju stavu iznad sebe. Ono što stoji iza poslednjeg numerisanog stava, a ne
    nastavlja njegovu rečenicu (potpisi, prevod sporazuma), ostaje zasebno i broji se dalje redom."""
    stavovi: list[dict] = []
    poslednji, rep, naslovi = 0, False, False

    def sledeca_oznaka(i: int) -> int | None:
        return next((int(m.group(1)) for x in redovi[i:] if (m := BROJ_STAVA_RE.match(x))), None)

    for i, red in enumerate(redovi):
        st = stavovi[-1] if stavovi else None
        naslovi = (naslovi or bool(NASLOV_NIVOA_RE.match(red))) and sledeca_oznaka(i) is None  # „Odsek 3.“ / „ZAJAM“
        if naslovi or FUSNOTA_GLASNIK_RE.match(red):
            napomene.append({"posle_clana": broj_clana, "tekst": red})
            continue
        m = BROJ_STAVA_RE.match(red)
        if m and not rep:
            n = int(m.group(1))
            podtacke = st["tacke"][-1].get("podtacke", []) if st and st["tacke"] and isinstance(st["tacke"][-1], dict) else []
            pm = BROJ_STAVA_RE.match(podtacke[-1]) if podtacke else None
            nastavlja_podtacke = pm is not None and int(pm.group(1)) == n - 1
            if (n > poslednji or (n == poslednji and m.group(2))) and (st is None or n <= poslednji + 20) and not nastavlja_podtacke:
                stavovi.append({"broj": m.group(1) + m.group(2), "tekst": red, "tacke": []})
                poslednji = n
                continue
        if st and st["tacke"] and PODTACKA_RE.match(red) and "nastavak" not in st:
            _dodaj_podtacku(st, red)
        elif st and st["tacke"] and CRTA_RE.match(red) and "nastavak" not in st:
            if isinstance(t := st["tacke"][-1], dict):
                t["podtacke"][-1] += f"\n{red}"  # alineja ispod podtačke
            else:
                st["tacke"][-1] = f"{t}\n{red}"  # alineja ispod tačke
        elif st and (TACKA_RE.match(red) or ZVEZDICA_TACKE_RE.match(red)):
            st["tacke"].append(red)
        elif not rep and (_nastavlja_recenicu(st, red) or sledeca_oznaka(i + 1) == poslednji + 1):
            _nastavi(st, red)
        else:
            rep = True
            poslednji += 1
            stavovi.append({"broj": str(poslednji), "tekst": red, "tacke": []})
    for i, s in enumerate(stavovi, 1):
        if s["broj"] == str(i):
            del s["broj"]
    return stavovi


def _nastavlja_recenicu(stav: dict, red: str) -> bool:
    kraj = stav.get("nastavak") or stav["tekst"]
    if stav["tacke"] and "nastavak" not in stav:
        t = stav["tacke"][-1]
        kraj = t if isinstance(t, str) else (t["podtacke"] or [t["tekst"]])[-1]
    return bool(KAZNA_RE.match(red) or CRTA_RE.match(red) or PODTACKA_RE.match(red) or red[0].islower()
                or not kraj.rstrip("* ").endswith((".", "!", "?", "“", "”", '"', ")")))


def delovi_stava(stav: dict) -> list[str]:
    """Tekst stava iz `clanovi.json` po redu: uvodni tekst, tačke, pa ono što stoji iza tačaka."""
    return [stav["tekst"], *(t["tekst"] for t in stav["tacke"]), *([stav["nastavak"]] if stav.get("nastavak") else [])]


def broj_stava(stav: dict, redni: int) -> str:
    """Broj stava u oznaci: odštampan broj ako se razlikuje od rednog."""
    return stav.get("broj") or str(redni)


def parse(text: str, podzakonski: bool = False) -> dict:
    """`podzakonski`: potpisni blok bilo gde u osnovnom tekstu završava akt; sve posle njega (i
    „članovi“ iz tabela priloga, npr. „Član 154.“ u šifarniku) ide u `prilozi`. Kod zakona se
    gleda samo poslednji član, jer zakon o potvrđivanju ima potpis ugovora usred teksta."""
    # Ulaz ima jedan pasus po liniji; normalizujemo CRLF i pismo.
    text = u_latinicu(text.replace("\r\n", "\n").replace("\r", "\n"))
    blocks = popravi_zaglavlja([b.strip() for b in re.split(r"\n\s*\n|\n", text) if b.strip()])
    # Redakcijske napomene o brisanim odredbama nisu tekst propisa: izdvajaju se
    # (uz broj prethodnog člana), da ne bi pomerile numeraciju stavova.
    napomene, ostalo, poslednji = [], [], None
    razdvojeni: list[str] = []
    for b in blocks:
        m = NAPOMENA_SPOJENA_RE.match(b)
        razdvojeni += [m.group(1), m.group(2)] if m else [b]
    blocks = razdvojeni
    for i, b in enumerate(blocks):
        if CLAN_RE.match(b):
            poslednji = CLAN_RE.match(b).group(1)
        j = i
        while j < len(blocks) and FUSNOTA_GLASNIK_RE.match(blocks[j]):
            j += 1  # niz fusnota („**… 24/2018“, „***… 5/2023“) do sledećeg člana
        if j > i and poslednji is not None and j < len(blocks) and CLAN_RE.match(blocks[j]):
            napomene.append({"posle_clana": poslednji, "tekst": b})
            continue
        if NAPOMENA_RE.match(b) or NAPOMENA_IZDAVACA_RE.match(b) or (CLAN_OPSEG_RE.match(b) and i + 1 < len(blocks)
                                    and NAPOMENA_RE.match(blocks[i + 1])):
            napomene.append({"posle_clana": poslednji, "tekst": b})
            if ostalo and ostalo[-1] != NAPOMENA_MESTO:
                ostalo.append(NAPOMENA_MESTO)
        else:
            ostalo.append(b)
    # naslov brisanog dela između dve napomene („Čl. 153-177đ / Prestali… / 2.2.6. Slivna vodna
    # naknada / Čl. 178. do 182. / Brisani su…“) nije stav: ide u napomene
    blocks = []
    for i, b in enumerate(ostalo):
        if (0 < i < len(ostalo) - 1 and ostalo[i - 1] == NAPOMENA_MESTO and ostalo[i + 1] == NAPOMENA_MESTO
                and is_heading_candidate(b) and not CLAN_RE.match(b)):
            napomene.append({"posle_clana": napomene[-1]["posle_clana"] if napomene else None, "tekst": b})
            continue
        if b == NAPOMENA_MESTO and blocks and blocks[-1] == NAPOMENA_MESTO:
            continue
        blocks.append(b)

    if podzakonski and not any(CLAN_RE.match(b) for b in blocks):
        return parse_bez_clanova(blocks, napomene)

    # Uvod: sve pre prvog člana (proglašenje, preambula, naslov, glasnik)
    first = next(i for i, b in enumerate(blocks) if CLAN_RE.match(b))
    uvod_end = first
    # naslovi neposredno ispred prvog člana pripadaju strukturi, ne uvodu
    while uvod_end > 0 and is_heading_candidate(blocks[uvod_end - 1]) and not GLASNIK_RE.search(blocks[uvod_end - 1]):
        uvod_end -= 1
    uvod = [b for b in blocks[:uvod_end] if b != NAPOMENA_MESTO]
    glasnik_osnovni = None
    for b in uvod:
        m = GLASNIK_RE.search(b)
        if m:
            glasnik_osnovni = split_glasnik(m.group(1))

    # Podela na segmente: osnovni tekst + "samostalni članovi" izmena
    segments: list[tuple[dict | None, list[str]]] = []
    cur_meta: dict | None = None
    cur: list[str] = []
    i = uvod_end
    while i < len(blocks):
        b = blocks[i]
        m = NEUNETE_RE.match(b)
        if m:
            ostatak = NEUNETE_OSTATAK_RE.sub("", b[m.end():], count=1).strip()
            if SAMOSTALNI_RE.match(ostatak):
                blocks[i] = ostatak  # obradi ga kao početak samostalnih članova
                continue
            i += 1
            continue
        m = SAMOSTALNI_RE.match(b)
        if m:
            segments.append((cur_meta, cur))
            cur_meta = {"naslov": m.group("naziv").strip(), "sluzbeni_glasnik": [m.group("broj"), *re.findall(r"\d+/\d{4}", m.group("jos"))]}
            cur = []
            i += 1
            continue
        cur.append(b)
        i += 1
    segments.append((cur_meta, cur))

    clanovi = []
    prilozi: list[dict] = []
    struktura = {"deo": None, "glava": None, "odeljak": None, "pododeljak": None}
    for seg_meta, seg in segments:
        # pronađi indekse članova
        idx = [k for k, b in enumerate(seg) if CLAN_RE.match(b)]
        # početak: naslovi pre prvog člana segmenta
        pre = seg[: idx[0]] if idx else seg
        bodies = []
        for n, k in enumerate(idx):
            end = idx[n + 1] if n + 1 < len(idx) else len(seg)
            bodies.append((k, seg[k + 1 : end]))
        pending_headings = [x for x in pre if x != NAPOMENA_MESTO]
        if not idx:
            napomene.extend({"posle_clana": None, "tekst": x} for x in pending_headings)
        kraj_akta = False
        for k, body in bodies:
            if kraj_akta:
                prilozi[-1]["tekst"] += [x for x in [seg[k]] + body if x != NAPOMENA_MESTO]
                continue
            # trailing heading kandidati na kraju tela pripadaju sledećem članu
            j = len(body)
            if seg_meta is None:
                while j > 0 and is_heading_candidate(body[j - 1]):
                    j -= 1
                # telo člana ne sme biti prazno (osim kad je u njemu bila samo napomena)
                if j == 0 and body and NAPOMENA_MESTO not in body:
                    j = 1
            if k == idx[-1]:  # iza poslednjeg člana nema naslova sledećeg: sve ide u prilog (ispod)
                content, trailing = body[:j], body[j:]
            else:
                content, trailing = odvoji_naslove(body, j, struktura, napomene, CLAN_RE.match(seg[k]).group(1))
            # samo poslednji član segmenta: potpis ugovora unutar zakona o potvrđivanju ostaje u tekstu
            p = (pocetak_potpisa(content, prilog=podzakonski and k == idx[-1]) if k == idx[-1] or (podzakonski and seg_meta is None)
                 else None)
            if p is not None and p > 0:
                prilozi.append({"posle_clana": CLAN_RE.match(seg[k]).group(1),
                                "tekst": [x for x in content[p:] + trailing if x != NAPOMENA_MESTO]})
                content, trailing = content[:p], []
                kraj_akta = podzakonski and seg_meta is None
            naslov = None
            hs = pending_headings
            if hs and seg_meta is None:
                struktura, naslov, izgubljeni = primeni_naslove(hs, struktura, spoji=je_niz_naslova(hs))
                # samo ispred prvog člana (ostale je `odvoji_naslove` već ostavio prethodnom članu)
                napomene.extend({"posle_clana": None, "tekst": hs[x]} for x in izgubljeni)
            elif hs:
                napomene.extend({"posle_clana": None, "tekst": x} for x in hs)
            stavovi = podeli_stavove([x for x in content if x != NAPOMENA_MESTO], napomene, CLAN_RE.match(seg[k]).group(1))
            broj = CLAN_RE.match(seg[k]).group(1)
            clan = {
                "broj": broj,
                "naslov": naslov,
                **{key: val for key, val in struktura.items()},
                "stavovi": stavovi,
            }
            if seg_meta is not None:
                clan = {"broj": broj, "samostalni_clan": seg_meta, "stavovi": stavovi}
            clanovi.append(clan)
            if k == idx[-1] and seg_meta is None and (ostatak := [x for x in trailing if x != NAPOMENA_MESTO]):
                # iza poslednjeg člana nema čiji bi to bio naslov: tabela ili spisak u prilogu bez oznake
                prilozi.append({"posle_clana": broj, "tekst": ostatak})
                trailing = []
            pending_headings = [x for x in trailing if x != NAPOMENA_MESTO]
    clanovi = ukloni_prazne_duplikate(clanovi, napomene)
    clanovi = izdvoj_fusnote_glasnika(clanovi, napomene)
    if podzakonski:
        oznaci_ponavljanja(clanovi)
    doc = {"uvod": uvod, "sluzbeni_glasnik": glasnik_osnovni, "clanovi": clanovi,
           "napomene_redakcije": napomene}
    if prilozi:
        doc["prilozi"] = prilozi
    return doc


def parse_bez_clanova(blocks: list[str], napomene: list[dict]) -> dict:
    """Akt čija osnovna jedinica nije član (vidi `bez_clanova.py`)."""
    delovi = bez_clanova.podeli([b for b in blocks if b != NAPOMENA_MESTO], TACKA_RE, PODTACKA_RE, GLASNIK_RE.search)
    oznaci_ponavljanja(delovi["clanovi"])
    glasnik = next((split_glasnik(m.group(1)) for b in delovi["uvod"] if (m := GLASNIK_RE.search(b))), None)
    doc = {"uvod": delovi["uvod"], "sluzbeni_glasnik": glasnik, "clanovi": delovi["clanovi"],
           "napomene_redakcije": napomene}
    if delovi["nejasno"]:
        doc["nejasna_numeracija"] = delovi["nejasno"]
    if delovi["prilog"]:
        doc["prilozi"] = [{"posle_clana": delovi["clanovi"][-1]["broj"], "tekst": delovi["prilog"]}]
    return doc


# stav koji je samo upućivanje redakcije, npr. „(vidi Odluku US - 65/2014-99)“
SAMO_VIDI_RE = re.compile(r"^\(?\s*[Vv]idi\b[^()]*\)?\.?$")


def _prazan(c: dict) -> bool:
    return all(SAMO_VIDI_RE.match(st["tekst"]) and not st["tacke"] for st in c["stavovi"])


def ukloni_prazne_duplikate(clanovi: list[dict], napomene: list[dict]) -> list[dict]:
    """Dva uzastopna člana istog broja u istom delu teksta, od kojih je jedan samo napomena
    PIS-a, jedan su član:
      * „Član 134a / Brisan je član 134a … (vidi …) / Član 134a / <novi tekst>“ ili
        „Član 13. / (vidi Odluku US …) / Član 13. / <tekst>“: ostaje drugi (važeći tekst);
      * „Član 3a / <tekst> / Član 3a. / Prestao je da važi (vidi …)“: ostaje drugi (član je
        prestao da važi, pa je bez stavova), a raniji tekst ide u napomene;
      * isti član ponovljen doslovno (isti stavovi): ostaje jedan.
    Uklonjeni stavovi idu u `napomene_redakcije`, da se ništa ne izgubi."""
    out: list[dict] = []
    for c in clanovi:
        p = out[-1] if out else None
        if (p is None or p["broj"] != c["broj"]
                or p.get("samostalni_clan") != c.get("samostalni_clan")):
            out.append(c)
            continue
        if p["stavovi"] == c["stavovi"]:
            continue
        if _prazan(p) or _prazan(c):
            napomene.extend({"posle_clana": p["broj"], "tekst": st["tekst"]} for st in p["stavovi"])
            if _prazan(p) and "samostalni_clan" not in c and not c.get("naslov") and p.get("naslov"):
                c = {**c, "naslov": p["naslov"]}
            out[-1] = c
            continue
        out.append(c)
    return out


def izdvoj_fusnote_glasnika(clanovi: list[dict], napomene: list[dict]) -> list[dict]:
    """Fusnote PIS-a o izmenama na kraju člana („**Službeni glasnik RS, broj 91/2010“,
    „***Službeni glasnik RS, broj 14/2016“) nisu stavovi: idu u napomene redakcije.
    Uklanjaju se samo sa kraja člana, pa se brojevi ostalih stavova ne menjaju."""
    out = []
    for c in clanovi:
        st = c["stavovi"]
        k = len(st)
        while k > 1 and FUSNOTA_GLASNIK_RE.match(st[k - 1]["tekst"]) and not st[k - 1]["tacke"]:
            k -= 1
        if k < len(st):
            napomene.extend({"posle_clana": c["broj"], "tekst": s["tekst"]} for s in st[k:])
            c = {**c, "stavovi": st[:k]}
        out.append(c)
    return out


def oznaci_ponavljanja(clanovi: list[dict]) -> None:
    """Isti broj člana (tačke) više puta u jednom aktu: odredbe aneksa ili dodatka prepisane iza osnovnog
    teksta, ili greška u numeraciji samog akta. Drugo i dalja pojavljivanja dobijaju `ponavljanje`
    (2, 3 …), koje ulazi u id („cl-4-p2“) i u oznaku; prvo zadržava običan id."""
    vidjeno: Counter = Counter()
    for c in clanovi:
        glasnik = tuple(c.get("samostalni_clan", {}).get("sluzbeni_glasnik") or ())[:1]
        kljuc = ("samostalni_clan" in c, glasnik, c.get("jedinica"), c["broj"])
        vidjeno[kljuc] += 1
        if vidjeno[kljuc] > 1:
            c["ponavljanje"] = vidjeno[kljuc]


def sufiks_ponavljanja(c: dict) -> str:
    return f"-p{c['ponavljanje']}" if "ponavljanje" in c else ""


def anchor_id(clan: dict, stav_idx: int | str) -> str:
    """Jedinstveno HTML sidro za stav (samostalni članovi dobijaju prefiks izm-<glasnik>)."""
    if "samostalni_clan" in clan:
        gl = (clan["samostalni_clan"]["sluzbeni_glasnik"] or ["nepoznat"])[0].replace("/", "-")
        return f"izm-{gl}-cl{clan['broj']}{sufiks_ponavljanja(clan)}-st{stav_idx}"
    if "jedinica" in clan:
        return f"{bez_clanova.id_jedinice('', clan)[1:]}{sufiks_ponavljanja(clan)}-st{stav_idx}"
    return f"cl{clan['broj']}{sufiks_ponavljanja(clan)}-st{stav_idx}"


def to_markdown(doc: dict) -> str:
    out = []
    for b in doc["uvod"]:
        out.append(b)
        out.append("")
    last = {}
    for c in doc["clanovi"]:
        if "samostalni_clan" in c:
            sm = c["samostalni_clan"]
            key = sm["naslov"] + str(sm["sluzbeni_glasnik"])
            if last.get("sam") != key:
                gl = ", ".join(sm["sluzbeni_glasnik"] or [])
                out += [f"## Odredbe koje nisu unete u prečišćen tekst: {sm['naslov']} (\"Sl. glasnik RS\", br. {gl})", ""]
                last = {"sam": key}
        else:
            for lvl, key in ((1, "deo"), (2, "glava"), (3, "odeljak"), (4, "pododeljak")):
                if c.get(key) and c.get(key) != last.get(key):
                    out += ["#" * (lvl + 1) + " " + c[key], ""]
                    last[key] = c[key]
                    for k2 in ("deo", "glava", "odeljak", "pododeljak")[lvl:]:
                        if k2 != key:
                            last[k2] = None if not c.get(k2) else last.get(k2)
        title = bez_clanova.naziv_jedinice(c) + (f" – {c['naslov']}" if c.get("naslov") else "")
        out += [f"###### {title}", ""]
        for n, s in enumerate(c["stavovi"], 1):
            out.append(f"<a id=\"{anchor_id(c, broj_stava(s, n))}\"></a>" + s["tekst"].replace("\n", "\n\n"))
            out.append("")
            for t in s["tacke"]:
                out.append("- " + (t["tekst"] if isinstance(t, dict) else t).replace("\n", "\n\n  "))
                if isinstance(t, dict) and t.get("podtacke"):
                    for pt in t["podtacke"]:
                        out.append("  - " + (pt["tekst"] if isinstance(pt, dict) else pt).replace("\n", "\n\n    "))
            if s["tacke"]:
                out.append("")
            if s.get("nastavak"):
                out += [s["nastavak"].replace("\n", "\n\n"), ""]
    for pr in doc.get("prilozi", []):
        posle = "" if any("jedinica" in c for c in doc["clanovi"]) else f" (posle člana {pr['posle_clana']})"
        out += [f"## Potpis i prilozi{posle}", ""]
        for x in pr["tekst"]:
            out += [x, ""]
    return "\n".join(out).rstrip() + "\n"


def assign_ids(doc: dict, akt: str) -> None:
    """Stabilni identifikatori: <akt>/cl-<broj>/st-<n>/t-<m>; <n> je odštampan broj stava ako ga akt ima.

    Samostalni članovi zakona o izmenama dobijaju prefiks izm-<broj glasnika>, a ponovljeni broj
    člana u podzakonskom aktu sufiks -p<n> (vidi `oznaci_ponavljanja`).
    """
    for c in doc["clanovi"]:
        if "samostalni_clan" in c:
            gl = (c["samostalni_clan"]["sluzbeni_glasnik"] or ["nepoznat"])[0].replace("/", "-")
            base = f"{akt}/izm-{gl}/cl-{c['broj']}"
        elif "jedinica" in c:
            base = bez_clanova.id_jedinice(akt, c)
        else:
            base = f"{akt}/cl-{c['broj']}"
        base += sufiks_ponavljanja(c)
        c["id"] = base
        for redni, st in enumerate(c["stavovi"], 1):
            n = broj_stava(st, redni)
            st["id"] = f"{base}/st-{n}"
            tacke_out = []
            for m, t in enumerate(st["tacke"], 1):
                if isinstance(t, dict):
                    entry = {"id": f"{base}/st-{n}/t-{m}", "tekst": t["tekst"]}
                    if t.get("podtacke"):
                        entry["podtacke"] = [
                            {"id": f"{base}/st-{n}/t-{m}/pt-{p}", "tekst": pt}
                            for p, pt in enumerate(t["podtacke"], 1)
                        ]
                    tacke_out.append(entry)
                else:
                    tacke_out.append({"id": f"{base}/st-{n}/t-{m}", "tekst": t})
            st["tacke"] = tacke_out


def obradi_sve(koren: Path) -> int:
    """Ponovna obrada svih `izvorni.txt` ispod `koren`, u više procesa (CI: rezultat mora biti isti)."""
    from concurrent.futures import ProcessPoolExecutor
    izvori = sorted(koren.rglob("izvorni.txt"))
    with ProcessPoolExecutor() as p:
        for _ in p.map(obradi, izvori, [i.parent for i in izvori], chunksize=8):
            pass
    return len(izvori)


def main() -> None:
    if sys.argv[1:2] == ["--sve"]:
        print(f"obrađeno akata: {obradi_sve(Path(sys.argv[2]))}")
        return
    src, dst = Path(sys.argv[1]), Path(sys.argv[2])
    doc = obradi(src, dst)
    print(f"{src}: {len(doc['clanovi'])} članova")


def obradi(src: Path, dst: Path) -> dict:
    """izvorni.txt (+ meta.json u dst) → dst/clanovi.json i dst/tekst.md; vraća razloženi akt."""
    meta_path = dst / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else None
    podzakonski = bool(meta) and meta.get("vrsta") not in ("ustav", "ustavni_zakon", "zakon", "zakonik")
    doc = parse(src.read_text(encoding="utf-8"), podzakonski=podzakonski)
    if meta:
        assign_ids(doc, meta["id"])
        doc = {"akt": meta["id"], "verzija": meta["verzija"]["zakljucno_sa"], **doc}
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "clanovi.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (dst / "tekst.md").write_text(to_markdown(doc), encoding="utf-8", newline="\n")
    return doc


if __name__ == "__main__":
    main()
