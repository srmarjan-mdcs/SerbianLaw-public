# Kolizije nad celim korpusom

Status: uvedeno 12. 12. 2026. Nastavlja izborni pilot (`alati/kandidati_kolizija.py`,
`lean/SerbianLaw/Kolizije/Pilot.lean`) na ceo korpus.

## Tok (posle svake izmene korpusa)

| Korak | Alat | Izlaz | Kada |
|---|---|---|---|
| 1. Kandidati, izborni pilot | `alati/kandidati_kolizija.py` | `kolizije/kandidati.json` | CI (`provera.yml`) proverava da je ažuran |
| 1. Kandidati, ceo korpus | `alati/kandidati_korpus.py` | `kolizije/kandidati-korpus.json` | lokalno pri ažuriranju baze; CI proverava da je ažuran |
| 1. Kandidati, podzakonski akt ↔ zakon iz osnova | `alati/kandidati_podzakonski.py` | `kolizije/kandidati-podzakonski.json` | lokalno pri ažuriranju baze; CI proverava da je ažuran |
| 1b. LLM ocena | `alati/oceni_kandidate.py` + Claude sesija (`/oceni-kolizije`) | `kolizije/ocene-llm.json` | lokalno, pri svakom ažuriranju baze; CI pada ako je preskočena |
| 2. Lean | `lean/SerbianLaw/Kolizije/` | `kolizije/nalazi-lean.json` | formalizabilni nalazi |
| Prikaz | `mcp/skripte/izgradi_indeks.py`, `sajt/izgradi.py` | `/nalazi/`, `/nalazi/<oblast>/`, MCP alat `nalazi` | `sajt-deploy.yml` |

Ocena kolizija se radi **lokalno**, u Claude sesiji na laptopu, pri svakom ažuriranju baze
(bez API ključa u GitHub Actions). Da korak ne bi bio zaboravljen:

- CI (`provera.yml`, posao `kolizije-korpus`) pada ako neki kandidat koji je nov ili izmenjen u odnosu na
  osnovnu granu nema važeću ocenu; poruka navodi tačne komande. Raniji kandidati bez ocene (zaostatak)
  daju samo upozorenje.
- Stavka je u šablonu PR-a (`.github/pull_request_template.md`) i u README-u (Ažuriranje baze).
- Sajt na `/nalazi/` prikazuje datum poslednje ocene i upozorenje kada neki kandidat čeka ocenu.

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
Izostavljaju se i prilozi koje je ingest ostavio u poslednjem članu zakona (Prostorni plan RS, tarife taksi,
prilozi i obrasci: oko 8.700 „stavova“ u 14 zakona), od prvog naslova priloga do kraja člana.

## Kandidati (korak 1)

1. **Sličnost**: TF-IDF (reči i parovi reči) nad stavovima; za svaki stav 8 najsličnijih stavova iz
   drugih akata sa kosinusom ≥ 0,55 (oko 29.000 parova). `--vektori` koristi bge-m3 vektore
   (isti kao produkcioni MCP) umesto TF-IDF-a.
2. **Signal** (par bez signala nije kandidat):
   - `vrednost`: ista veličina u istom kontekstu („N dana od dana dostavljanja rešenja“), a različit
     broj; dani, radni dani, meseci, godine, sati, %, dinari, evri; brojevi i ciframa i rečima. Dani,
     meseci i godine su jedna veličina (trajanje u danima, tolerancija 2 %), pa se „tri meseca“ poredi sa
     „60 dana“, a „12 meseci“ je isto što i „jedna godina“;
   - `modalnost`: kosinus ≥ 0,7, a jedna odredba dopušta ili nalaže („može“, „dužan je“), druga isključuje
     („ne može“, „nije dužan“).
3. **Ista materija** (deterministički filter): par sa signalom se odbacuje kad je očigledno da odredbe
   ne uređuju istu stvar: obe se odnose na akt iz svog zakona („rešenje iz stava 1. ovog člana“), obe
   navode različitu inspekciju, ili su obe uslovi radnog iskustva za zvanja i funkcije. Na 511 ranije
   ocenjenih kandidata filter je odbacio 263 (256 „nije ista materija“, 7 „razlika dopuštena“, nijednu
   koliziju). Broj odbačenih po razlogu je u `obuhvat.odbaceno_parova`.
4. **Odnos**: `vertikalni` (Ustav ↔ zakon, *lex superior*) ili `horizontalni` (zakon ↔ zakon,
   *lex specialis* / *lex posterior*; `noviji` je akt sa novijim brojem Sl. glasnika). Strane para se
   ređaju po hijerarhiji, pa po oznaci odredbe, nikad po datumu izmene akta.

**Ograničenja ovog koraka.** `noviji` je po aktu, ne po odredbi: u prečišćenom tekstu se ne zna kada je
pojedinačni stav poslednji put menjan, pa *lex posterior* po aktu ne mora da važi za odredbu (to piše i u
ulazu za ocenu). *Lex specialis* se ne određuje automatski, nego ga procenjuje ocena. Ustav je u pretrazi, ali
prvo pokretanje nema vertikalnih kandidata, pa grana *lex superior* još nije proverena na stvarnim podacima.
Odnos zakon ↔ podzakonski akt pokriva poseban alat (sledeći odeljak).
5. **Oznaka** `H-xxxxxxxx` je heš para odredbi: ne menja se kada se korpus dopuni, pa se na nju
   mogu vezati LLM ocene i stručne ocene.

Rezultat je deterministički (fiksne verzije u `alati/requirements-kolizije.txt`); traje 3 do 8 minuta.
Prvo pokretanje: 505 kandidata u 17 oblasti.

## Podzakonski akt ↔ zakon (korak 1, *lex superior*)

`alati/kandidati_podzakonski.py` svaku odredbu podzakonskog akta poredi samo sa zakonima iz njegovog osnova
donošenja (`meta.json → osnov_donosenja`). To je odnos u kome je kolizija najverovatnija: pravilnik se ne uskladi
kada se zakon promeni. Prvo pokretanje (30. 12. 2026): 9.832 akta, oko 418.000 stavova, 269 kandidata, 22 verovatne
kolizije, 53 dopuštene razlike. Signal `nadleznost` je istog dana dodao 44 kandidata i 6 verovatnih kolizija.

- Sličnost je TF-IDF, do 5 suseda sa kosinusom ≥ 0,35 (prag je niži nego među zakonima jer je krug poređenja uzak).
- Signali: `vrednost`, `vrednost-siri` (ista jedinica bez zajedničke vrednosti, kosinus ≥ 0,6), `modalnost` i
  `nadleznost` (ista radnja, drugi organ, kosinus ≥ 0,45).
  Veličina koja se već složila sa sličnijim stavom zakona se ne prijavljuje. Po stavu ostaju najviše dva para.
- Van pretrage: međunarodni ugovori, akti bez povezanog osnova, odluke o referendumu, uslovi radnog iskustva i osnivački
  akti prema Zakonu o privrednim društvima.
- Nije pokriveno: podzakonski akt prema zakonu koji mu nije osnov, podzakonski akti međusobno i neslaganja koja nisu
  u broju, zabrani ni nadležnom organu.

`prva` je zakon, `druga` podzakonski akt. U bazi su to uloge `visa` i `niza`, a opis kolizije navodi pravilo rešavanja.

## LLM ocena (korak 1b), lokalno

```
python3 alati/kandidati_kolizija.py && python3 alati/kandidati_korpus.py && python3 alati/kandidati_podzakonski.py
python3 alati/oceni_kandidate.py pripremi          # → kolizije/rad/za-ocenu.jsonl (do 200 parova po turi)
# u Claude sesiji: /oceni-kolizije  (uputstvo: .claude/commands/oceni-kolizije.md) → kolizije/rad/ocene.jsonl
python3 alati/oceni_kandidate.py upisi kolizije/rad/ocene.jsonl
python3 alati/oceni_kandidate.py stanje            # ponavlja se dok ne bude 0 koji čekaju ocenu
```

Za svaki par Claude dobija obe odredbe (akt, član, stav, brojevi Sl. glasnika), signal i odnos, i upisuje
`kolizija` / `razlika-dopustena` / `nije-ista-materija`, pravilo kolizije, obrazloženje sa oznakama odredbi i
da li je razlika formalizabilna (za Lean). `upisi` proverava dozvoljene vrednosti i oznake.

**Inkrementalno:** ocena važi dok se tekst nijedne od dve odredbe ne promeni (heš teksta u oceni). Pri
ažuriranju baze ocenjuju se samo parovi u kojima je bar jedna strana nova ili izmenjena, uključujući parove
nove odredbe sa postojećim zakonima. Heš se čuva po oznaci odredbe, pa redosled strana u paru nije bitan.
Ako se odredba izmeni ili ukine, ocena njenih parova se briše iz registra (na sajtu do nove ocene stoji
„LLM ocena zastarela“ sa ranijom ocenom). Par koji samo ispadne iz kandidata (TF-IDF je globalan, pa dopuna
korpusa pomera sličnost) zadržava ocenu kao keš. Već ocenjeni korpus se ne analizira ponovo. Jednokratno
treba oceniti zaostatak koji postoji pre uvođenja ovog koraka (514 kandidata, 12. 12. 2026).

Na sajtu: `nije-ista-materija` se ne prikazuje; ostalo nosi oznaku „LLM ocena“ (nije dokaz ni pravno mišljenje).

### Dodatni uslov u nižoj normi

Kad niža norma uvodi uslov koga u višoj nema, to nije samo po sebi kolizija. Uslov koji pravo *oduzima*
(lice koje ga po Ustavu ima, po zakonu ga nema) jeste kandidat za koliziju. Uslov koji samo određuje *gde, kada
ili kako* se pravo ostvaruje (prebivalište, nadležnost, rok, postupak) proverava se prema višem aktu: ako ga on
sam predviđa ili upućuje na zakon, razlika je dopuštena (*lex superior* ne ruši nižu normu). Primer: K-0003,
prebivalište iz čl. 3 st. 1 ZLI prema čl. 52 st. 1 Ustava, uz čl. 176 st. 1 i čl. 52 st. 3 Ustava. Isto merilo
važi za LLM ocenu (`.claude/commands/oceni-kolizije.md`) i za status nalaza u `Kolizije/Pilot.lean`.

## Lean (korak 2)

Formalizabilni nalazi (rokovi, pragovi, iznosi) za koje LLM kaže da je ista materija prevode se u
Lean po uzoru na `Kolizije/Pilot.lean`: vrednosti vezane za član, verziju i heš teksta, dokaz da su
opsezi saglasni ili ne, i koje pravilo kolizije razrešava odnos. Ostali nalazi ostaju „LLM ocena“.

Brojčani kandidati se prevode automatski, bez LLM-a: `python3 alati/lean_brojcani.py` za svaki kandidat sa
važećom ocenom `razlika-dopustena` ili `kolizija` i `formalizabilno: true` izdvaja vrednosti iz teksta
(isto kao brojčani signal) i piše `lean/SerbianLaw/Kolizije/Brojcani.lean` (reference, vrednosti, teorema
`razlicito` sa dokazom `decide`, pravilo iz ocene) i `kolizije/lean-brojcani.json`. Lean potvrđuje da
razlika u vrednostima postoji; pravilo razrešavanja je ocena, ne dokaz. CI proverava da su oba fajla ažurna
(`--proveri`), a `lake build` proverava dokaze.

**Granice (`lean/SerbianLaw/Osnove/Granica.lean`).** Broj sam ne govori šta odredba dopušta: „u roku od 15 dana“ je gornja
granica, „ne može biti kraći od 15 dana“ donja, „u visini od 100%“ tačna vrednost. Kad tekst jednoznačno kaže smer,
generator za par dodaje:

| Teorema | Šta dokazuje |
|---|---|
| `primer` | konkretna vrednost koju jedna odredba dopušta, a druga ne (prigovor podnet devetog dana) |
| `uklopljeno` | sve što dopušta uža odredba dopušta i šira, za svaku vrednost |
| `nespojivo` | nijedna vrednost ne zadovoljava obe odredbe |

Provere `uklopljena` i `nespojive` su dokazano tačne i potpune (`uklopljena_iff`, `nespojive_iff`). Kad stav ima više
vrednosti u istom kontekstu, granica se bira ručno u `kolizije/granice-izbor.json`; generator pada ako vrednost ne postoji
u tekstu. Uža niža norma nije sama po sebi kolizija (kolektivni ugovor sme da da više od zakona) niti je uvek dopuštena
(pravilnik ne sme da skrati rok za žalbu): to razlikuje ocena, a ne dokaz.

**Nadležnosti.** Signal `nadleznost` u `alati/kandidati_podzakonski.py` nalazi stavove koji istu radnju („bira“, „obrazuje“,
„vodi evidenciju“) poveravaju različitim organima. `python3 alati/lean_nadleznosti.py` za ocenjene parove piše
`lean/SerbianLaw/Kolizije/Nadleznosti.lean` i `kolizije/lean-nadleznosti.json`, sa dokazom da nijedan navedeni organ nije
ovlašćen po obe odredbe. Prepoznaju se samo organi i glagoli sa spiska u alatu, u nominativu uz glagol ili kao primalac
žalbe, prigovora, zahteva ili prijave.
