# Doprinos

Hvala na interesovanju. Projekat je otvoren i nekomercijalan. Komunikacija u
issue-ima i PR-ovima je na srpskom (latinica ili ćirilica), a engleski je
takođe u redu.

## Pravila

- **Izvor teksta je samo PIS** (pravno-informacioni-sistem.rs). Ne dodaji
  tekstove iz komercijalnih baza (paragraf.rs i sl.) niti iz drugih izvora
  koji nisu zvanični. Novi akt se dodaje alatom `alati/izvori/pis_tekst.py`,
  pa `alati/ingest.py`.
- **Ne menjaj ručno** `izvorni.txt`, `clanovi.json` ni `tekst.md`; oni se
  generišu. Ako je parser pogrešio, popravi parser i dodaj test u `testovi/`.
- **Lean reference** vezuj za tačan član, stav i verziju, sa `tekstHash`
  (`ref "zinp" "60" 2 "47/2026" (some "…")`).
- **Nalaz o koliziji** neka ima odredbe, status (`saglasno`,
  `kandidatZaOcenu`, `kolizija`, `anomalija`, `pravnaPraznina` …) i, gde je
  moguće, teoremu ili kontraprimer u Lean-u.
- Bez tajni u repozitorijumu (tokeni, ključevi, lični podaci, lokalne
  putanje). Keš preuzimanja je van repoa (`../SerbianLaw-kes`).
- Poštuj izvore: kroz `alati/izvori/mreza.py` (1 zahtev na 5 s, robots.txt).

## Pre PR-a

```bash
python3 -m unittest discover -s testovi
python3 alati/proveri_korpus.py
python3 alati/proveri_reference.py          # ili --lean, ako imaš Lean
python3 alati/kandidati_kolizija.py && git diff --exit-code kolizije/
(cd lean && lake build)
```

Doprinosom pristaješ da se kod objavi pod MIT, a podaci i dokumentacija pod
CC0 1.0 (vidi `README.md`).

Ništa u ovom repozitorijumu nije pravni savet.

## Stručne ocene nalaza

Pravnici mogu da ocene nalaze o neusklađenosti formularom na GitHub-u, uz ime
i stručni kredencijal. Uputstvo: [docs/strucne-ocene.md](docs/strucne-ocene.md).
