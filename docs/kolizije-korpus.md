# Kolizije nad celim korpusom

Status: uvedeno 12. 12. 2026. Nastavlja izborni pilot (`alati/kandidati_kolizija.py`,
`lean/SerbianLaw/Kolizije/Pilot.lean`) na ceo korpus.

## Tok (posle svake izmene korpusa)

| Korak | Alat | Izlaz | Kada |
|---|---|---|---|
| 1. Kandidati, izborni pilot | `alati/kandidati_kolizija.py` | `kolizije/kandidati.json` | CI (`provera.yml`) proverava da je ažuran |
| 1. Kandidati, ceo korpus | `alati/kandidati_korpus.py` | `kolizije/kandidati-korpus.json` | CI proverava; `kolizije.yml` osvežava na `main` |
| 1b. LLM ocena | `alati/oceni_kandidate.py` | `kolizije/ocene-llm.json` | `kolizije.yml`, samo novi i izmenjeni parovi |
| 2. Lean | `lean/SerbianLaw/Kolizije/` | `kolizije/nalazi-lean.json` | formalizabilni nalazi |
| Prikaz | `mcp/skripte/izgradi_indeks.py`, `sajt/izgradi.py` | `/nalazi/`, `/nalazi/<oblast>/`, MCP alat `nalazi` | `sajt-deploy.yml` |

Radni tok `kolizije.yml` se pokreće posle izmene `propisi/**` na `main` grani (i ručno), osvežava
kandidate, ocenjuje nove parove ako postoji secret `ANTHROPIC_API_KEY` i otvara PR. Merge tog PR-a
objavljuje sajt.

## Obuhvat

U pretrazi su matični zakoni i Ustav (649 akata, 127.465 stavova). Van pretrage su:

| Skup | Akata | Zašto |
|---|---:|---|
| Zakoni o potvrđivanju međunarodnih ugovora | 577 | tekst ugovora; odnos ugovora i zakona je posebno pitanje |
| Budžeti, završni računi, finansijski planovi | 38 | godišnji iznosi se razlikuju po prirodi |
| Pojedinačni finansijski zakoni (krediti, garancije, preuzimanje obaveza) | 134 | ugovorni uslovi, ne opšta pravila |
| Zakoni o izmenama | 3 | već su u prečišćenim tekstovima |

Unutar zakona se izostavljaju kaznene odredbe (različite kazne u različitim zakonima nisu kolizija),
prelazne i završne odredbe i rokovi za stupanje na snagu, primenu i podzakonske akte.

## Kandidati (korak 1)

1. **Sličnost**: TF-IDF (reči i parovi reči) nad stavovima; za svaki stav 8 najsličnijih stavova iz
   drugih akata sa kosinusom ≥ 0,55 (oko 29.000 parova). `--vektori` koristi bge-m3 vektore
   (isti kao produkcioni MCP) umesto TF-IDF-a.
2. **Signal** (par bez signala nije kandidat):
   - `vrednost`: ista veličina u istom kontekstu („N dana od dana dostavljanja rešenja“), a različit
     broj; dani, radni dani, meseci, godine, sati, %, dinari, evri; brojevi i ciframa i rečima;
   - `modalnost`: kosinus ≥ 0,7, a jedna odredba dopušta ili nalaže („može“, „dužan je“), druga isključuje
     („ne može“, „nije dužan“).
3. **Odnos**: `vertikalni` (Ustav ↔ zakon, *lex superior*) ili `horizontalni` (zakon ↔ zakon,
   *lex specialis* / *lex posterior*; `noviji` je akt sa novijim brojem Sl. glasnika).
4. **Oznaka** `H-xxxxxxxx` je heš para odredbi: ne menja se kada se korpus dopuni, pa se na nju
   mogu vezati LLM ocene i stručne ocene.

Rezultat je deterministički (fiksne verzije u `alati/requirements-kolizije.txt`); traje oko 8 minuta.
Prvo pokretanje: 505 kandidata u 17 oblasti.

## LLM ocena (korak 1b)

Za svaki par model dobija obe odredbe (akt, član, stav, brojevi Sl. glasnika), signal i odnos, i vraća
strukturisan odgovor: `kolizija` / `razlika-dopustena` / `nije-ista-materija`, pravilo kolizije,
obrazloženje sa oznakama odredbi i da li je razlika formalizabilna (za Lean).

- Dva prolaza: `OCENA_MODEL` (podrazumevano Claude Haiku 5.5) ocenjuje sve, `OCENA_DRUGI_MODEL`
  (podrazumevano Claude Opus 5.5) ponovo ocenjuje one koje je prvi označio kao koliziju. Menja se
  GitHub promenljivim (`vars`), bez izmene koda.
- Message Batches API (50% jeftinije); `--najvise` ograničava broj parova u jednom pokretanju.
- Ocena važi dok se tekst nijedne odredbe ne promeni (heš), pa se posle izmene korpusa šalju samo
  novi i izmenjeni parovi. `--procena` ispisuje broj parova i procenu troška bez poziva API-ja.
- Na sajtu: `nije-ista-materija` se ne prikazuje; ostalo nosi oznaku „LLM ocena“ (nije dokaz ni
  pravno mišljenje).

Procena troška za 514 kandidata (`--procena`): oko 0,05 USD sa Haiku 5.5, 1 USD sa Sonnet 5.5 i 2 USD sa Opus 5.5. Ako se u ocenu uključe i parovi bez
signala (do ~29.000), procena je oko 3 USD sa Haiku 5.5, 50–100 USD sa Sonnet 5.5 i 100–200 USD
sa Opus 5.5 (Batch API).

## Lean (korak 2)

Formalizabilni nalazi (rokovi, pragovi, iznosi) za koje LLM kaže da je ista materija prevode se u
Lean po uzoru na `Kolizije/Pilot.lean`: vrednosti vezane za član, verziju i heš teksta, dokaz da su
opsezi saglasni ili ne, i koje pravilo kolizije razrešava odnos. Ostali nalazi ostaju „LLM ocena“.
