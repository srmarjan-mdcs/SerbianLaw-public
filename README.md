# SerbianLaw

Otvoren, nekomercijalan projekat za sistematizaciju zakona i podzakonskih
akata Republike Srbije: kanonski strukturisan korpus propisa (član / stav /
tačka) sa verzijama po Službenom glasniku, selektivna formalizacija u
[Lean 4](https://lean-lang.org/) i automatska provera usklađenosti propisa
(detekcija kolizija).

> **Ovo nije pravni savet.** Sadržaj repozitorijuma (tekstovi, strukture,
> formalizacije, nalazi o kolizijama i sve tumačenje) služi istraživanju i
> obrazovanju. Može biti nepotpun, zastareo ili pogrešan. Merodavan je samo
> tekst objavljen u „Službenom glasniku Republike Srbije“. Za konkretan
> pravni problem obratite se advokatu ili drugom kvalifikovanom stručnjaku.

## Ciljevi

- konverzija zakona i podzakonskih akata u strukturisan, citabilan oblik i,
  gde ima smisla, u Lean;
- testovi kompatibilnosti različitih propisa i detekcija akata u koliziji;
- praćenje Službenog glasnika i ažuriranje propisa kroz verzije;
- laka pretraga i tumačenje: izlaganje slučaja i tumačenje potkrepljeno
  citatima tačnih odredbi.

## Arhitektura

1. **Kanonski korpus** (`propisi/`): svaki akt ima `meta.json` (identitet,
   vrsta, brojevi Sl. glasnika, verzija, izvor i SHA-256), `izvorni.txt`
   (tekst iz PIS-a), `clanovi.json` (član/stav/tačka sa stabilnim
   identifikatorima, npr. `zinp/cl-60/st-2`) i `tekst.md` (čitljiv prikaz sa
   sidrima za citiranje).
2. **Lean selektivno** (`lean/`): formalizuju se samo odredbe koje to
   dozvoljavaju (rokovi, uslovi, raspodela mandata). Svaka formalizacija je
   vezana za tačan član, stav i verziju, uz heš teksta, pa CI otkriva kada se
   citirana odredba promeni.
3. **Kolizije u dva koraka**, nad celim korpusom i automatski posle svake
   izmene: pretraga predlaže kandidate (`kolizije/kandidati-korpus.json`, `kolizije/kandidati-podzakonski.json`,
   izborni pilot u `kolizije/kandidati.json`), LLM ih ocenjuje
   (`kolizije/ocene-llm.json`), a Lean potvrđuje ili opovrgava gde je moguće
   (`lean/SerbianLaw/Kolizije/`). Detalji: [docs/kolizije-korpus.md](docs/kolizije-korpus.md).
4. **Hijerarhija i vremensko važenje** su u modelu od početka: *lex superior*,
   *lex specialis* i *lex posterior*, objava, stupanje na snagu i odložena
   primena.
5. **Registar i praćenje** (`registar/`, `alati/izvori/`): popis svih akata
   iz PIS-a i pažljivo preuzimanje (1 zahtev na 5 s, keš, robots.txt).

Detalji: [docs/arhitektura.md](docs/arhitektura.md),
[docs/plan-pokrivanja-korpusa.md](docs/plan-pokrivanja-korpusa.md),
[docs/izvori-pis.md](docs/izvori-pis.md).

## Pilot: Ustav i izborni zakoni

Tekstovi su iz Pravno-informacionog sistema RS (stanje 5. 12. 2026). Broj
članova ne obuhvata odredbe koje nisu unete u prečišćen tekst.

| Akt | ID | Sl. glasnik RS | Članova |
|---|---|---|---|
| Ustav Republike Srbije | `ustav-rs` | 98/2006, 115/2021, 16/2022 | 206 (+165a) |
| Zakon o izboru narodnih poslanika | `zinp` | 14/2022, 47/2026 | 181 |
| Zakon o lokalnim izborima | `zli` | 14/2022, 35/2024, 47/2026 | 101 |
| Zakon o izboru predsednika Republike | `zipr` | 14/2022, 47/2026 | 37 |
| Zakon o jedinstvenom biračkom spisku | `zjbs` | 104/2009, 99/2011, 44/2024, 96/2025 | 50 |

### Šta je formalizovano u Lean-u

- **Hijerarhija i pravila kolizije** (`Osnove/Akt.lean`, `Osnove/Kolizija.lean`):
  parcijalni poredak (DAG) po Ustavu čl. 194–195 uz teritorijalnu nadležnost,
  vremensko važenje po odredbi na kalendarskoj osi (objava, stupanje na snagu,
  odložena primena, prestanak), semantički *lex specialis*, *lex superior →
  specialis → posterior*; dokazano da Ustav uvek ima prednost, da su pravilnik
  ministarstva i statut AP neuporedivi i da posebna ranija norma ima prednost
  nad opštom kasnijom.
- **Granice i nadležnosti** (`Osnove/Granica.lean`, `Kolizije/Brojcani.lean`,
  `Kolizije/Nadleznosti.lean`): šta odredba dopušta („najmanje“, „najviše“,
  „tačno“) i ko je ovlašćen, sa dokazanim primerom za svaki par koji se razlikuje.
- **Izborno pravo** (`Izbori/IzbornoPravo.lean`): Ustav čl. 52 i čl. 3 ZINP,
  ZIPR, ZLI, uključujući semantički dokaz da je ZLI poseban u odnosu na ZINP.
- **Rokovi** (`Izbori/Rokovi.lean`): Ustav čl. 101, 109, 114 i ZINP čl. 60,
  ZIPR čl. 10 i čl. 22 (sa konkretnim rokovima 3 + 15 dana za rešenje i ponovno glasanje).
- **Raspodela mandata** (`Izbori/Raspodela.lean`): cenzus 3%, D'Hondt sa 250
  mandata, uvećanje količnika manjinskih lista za 35% (ZINP čl. 128, 129, 140)
  sa dokazanim opštim invarijantama (zbir ≤ 250, granica broja kandidata, 0
  mandata za liste bez učešća) i formalnim dokazima paradoksa i praznina.

### Prvi nalazi kompatibilnosti (`Kolizije/Pilot.lean`)

Statusi nalaza: `saglasno`, `razlikaDopustena`, `kandidatZaOcenu`, `kolizija`
(odnos dve norme) i `anomalija` / `pravnaPraznina` (svojstvo jednog uređenja,
nije sukob dve norme).

| ID | Odredbe | Rezultat |
|---|---|---|
| K-0001 | Ustav 52/1 ↔ ZINP 3/1 | **saglasno** – dokazano: svako kome Ustav garantuje izborno pravo ima ga i po ZINP |
| K-0002 | Ustav 52/1 ↔ ZINP 3/2 | ZINP je **širi** (delimično lišeni poslovne sposobnosti) – proširenje garancije, ne kolizija |
| K-0003 | Ustav 52/1 ↔ ZLI 3/1 | **dopuštena razlika** – ZLI dodaje prebivalište u JLS, koje ne oduzima izborno pravo nego određuje gde se ostvaruje (Ustav čl. 176 st. 1, čl. 52 st. 3) |
| K-0004 | Ustav 101/1 ↔ ZINP 60/2 | **saglasno** – dokazano: svaki dopušten dan glasanja je u roku od 60 dana |
| K-0005 | Ustav 114/2 ↔ ZIPR 10/4, 22/1 | **zavisi od tumačenja** „okončanja“ izbora: ako se računa i ponovno glasanje, ZIPR dopušta prekoračenje roka od 60 dana (kontraprimer sa rokovima iz čl. 22 st. 1: prvo glasanje 60. dana, ponovno 74. dana) |
| K-0006 | ZINP 128/1, 140/2 | **anomalija (nemonotonost manjinskog praga)** – dokazano: zbog bonusa +35% samo ispod 3%, manjinska lista prelaskom cenzusa (2.999 → 3.000 glasova na 100.000 birača) gubi 3 mandata zbog jednog glasa više |
| K-0007 | ZINP 129/2, 129/3 | **pravna praznina** – dokazano: čl. 129 st. 3 ne uređuje slučaj kada su jednaki i količnik i broj glasova; kod 3 liste sa po 30.000 glasova poslednji (250.) mandat ostaje neodređen (potrebno proveriti RIK-ovo uputstvo za sprovođenje izbora) |

## Korišćenje

```bash
# Lean (potreban elan; verzija u lean/lean-toolchain)
cd lean && lake build

# Preuzimanje teksta akta iz PIS-a (guid iz registar/pis/popis.jsonl)
python3 alati/izvori/pis_tekst.py preuzmi 97c1e276-99f6-407f-8d5a-a44c564201f4 \
        propisi/zakoni/izbori/zakon-o-izboru-narodnih-poslanika

# Obrada izvornog teksta u strukturisan oblik
python3 alati/ingest.py propisi/zakoni/izbori/zakon-o-izboru-narodnih-poslanika/izvorni.txt \
        propisi/zakoni/izbori/zakon-o-izboru-narodnih-poslanika

# Testovi
python3 -m unittest discover -s testovi

# Provera integriteta korpusa (SHA-256, metapodaci, jedinstveni ID-jevi i HTML sidra)
python3 alati/proveri_korpus.py

# Provera Lean referenci, tekstualnih heševa i Akti.lean (direktno iz Lean okruženja)
python3 alati/proveri_reference.py --lean

# Statička provera Lean referenci (bez instaliranog Lean-a)
python3 alati/proveri_reference.py

# Kandidati za kolizije (korak 1 – vertikalni i horizontalni parovi)
python3 alati/kandidati_kolizija.py
```

## Ažuriranje baze

Nove brojeve Sl. glasnika preuzima i upisuje kao nove verzije `python3 alati/prati_glasnik.py sve`
(u Claude sesiji: `/prati-glasnik`), vidi [docs/pracenje-glasnika.md](docs/pracenje-glasnika.md).

Posle svake izmene korpusa (novi akt, novi broj Sl. glasnika):

1. obrada i provera: `alati/ingest.py`, `alati/proveri_korpus.py`, `alati/proveri_reference.py`;
2. kandidati kolizija: `python3 alati/kandidati_kolizija.py && python3 alati/kandidati_korpus.py && python3 alati/kandidati_podzakonski.py`;
3. **LLM ocena kolizija, lokalno u Claude sesiji**: `/oceni-kolizije`
   ([.claude/commands/oceni-kolizije.md](.claude/commands/oceni-kolizije.md)); ocenjuju se samo novi i
   izmenjeni parovi. CI pada ako je ovaj korak preskočen.

Isti spisak je u šablonu PR-a. Detalji: [docs/kolizije-korpus.md](docs/kolizije-korpus.md).

## MCP server i API

Pilot remote MCP servera i JSON API-ja (Cloudflare Workers + D1 + Vectorize)
nad ovim korpusom: [mcp/README.md](mcp/README.md).

## Izvori

Jedini izvor teksta propisa je
[Pravno-informacioni sistem Republike Srbije](https://www.pravno-informacioni-sistem.rs/)
(PIS): redakcijski prečišćen tekst, preuzet alatom `alati/izvori/pis_tekst.py`.
`izvorni.txt` je ćirilični tekst kakav je u PIS-u, a `tekst.md` i
`clanovi.json` su latinična transliteracija. Prečišćeni tekst je
nezvaničan; merodavan je tekst objavljen u Službenom glasniku RS.
Komercijalne pravne baze se ne koriste kao izvor teksta.

## Licenca

- **Kod** (`alati/`, `lean/`, `mcp/`, `testovi/`, `.github/`): [MIT](LICENSE).
- **Podaci i dokumentacija** (`propisi/`, `registar/`, `kolizije/`,
  `docs/`): [CC0 1.0](LICENSE-DATA), bez ikakvih uslova.

Sami propisi nisu predmet autorskog prava (Zakon o autorskom i srodnim
pravima, čl. 6). CC0 se odnosi na ono što ovaj projekat dodaje: strukturu,
identifikatore, metapodatke i nalaze.

## Doprinos

Vidi [CONTRIBUTING.md](CONTRIBUTING.md).
