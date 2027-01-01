---
description: Preuzmi nove brojeve Sl. glasnika i upiši izmene kao nove verzije članova
---

Osveži korpus novim brojevima „Službenog glasnika RS“ i otvori PR. Uputstvo i pravila: docstring u
`alati/prati_glasnik.py` i docs/pracenje-glasnika.md.

1. Kreni od najnovijeg `main`-a, na novoj grani. Ako već postoji otvoren PR „[claude] Sl. glasnik RS …“,
   ne otvaraj drugi: javi da prethodni čeka spajanje i stani.
2. `python3 alati/prati_glasnik.py provera`: izlaz 0 znači da nema novog broja (javi u jednoj rečenici i
   stani), izlaz 10 da ima. Izlaz 3 znači da nije poznato (PIS vraća praznu listu): nastavi korakom 3, a ako popis
   ne nađe nijednu izmenu, javi da nema novog broja i stani.
3. `python3 alati/prati_glasnik.py sve` (oko sat vremena, 1 zahtev na 5 s; pokreni u pozadini). Posle prekida
   ista komanda sa `--datum` prvog pokretanja nastavlja iz keša.
4. Pročitaj `registar/pracenje/<datum>.md`. Za svaki akt sa neobično mnogo izmenjenih članova uporedi
   `git diff` njegovog `izvorni.txt`: greška parsera nije izmena propisa. „Nestali iz registra“ proveri pojedinačno.
5. Provere: `python3 alati/proveri_korpus.py`, `python3 alati/kvalitet_korpusa.py --proveri` (nove nalaze
   pogledaj; `--azuriraj` tek kad su stvarno svojstvo izvora), `python3 alati/proveri_reference.py`,
   `python3 alati/potpunost.py izmeri --kes <keš praćenja>` sa `--samo <id>` za svaki izmenjen akt iz izveštaja. Zastarela
   Lean referenca znači da je formalizovana odredba izmenjena: uskladi formalizaciju, ne samo heš.
6. Kolizije: uradi sve iz `.claude/commands/oceni-kolizije.md`.
7. Otvori PR „[claude] Sl. glasnik RS <od>–<do>“ sa izveštajem iz koraka 4 u opisu.

Objavljivanje sajta i baze (`mcp/skripte/objavi.py`) nije deo ovog posla: radi se posle spajanja.
