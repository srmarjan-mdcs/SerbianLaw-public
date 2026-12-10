# Lokalna provera predloga zakona (Lean 4 + MCP)

Ako pišete predlog zakona, amandman ili podzakonski akt, njegovu tehničku
usklađenost sa Ustavom i postojećim zakonima iz korpusa možete proveriti
**potpuno lokalno na svom računaru** — bez slanja neobjavljenog teksta na
spoljne servere.

## Kako funkcioniše

Provera spaja dva otvorena dela ovog projekta:

1. **Lawgika MCP server (za pronalaženje važećih normi):** vaš AI asistent
   (Claude Code, Cursor, VS Code…) preko javnog MCP servera pronalazi
   relevantne odredbe Ustava i važećih zakona (`pretrazi`, `upucivanja`,
   `pojmovnik`), proverava koje od njih su već formalizovane u Lean-u
   (`proveri_formalno`, `kolizije`) i preuzima tačne brojeve Službenog glasnika.
2. **Lean 4 biblioteka `SerbianLaw` (za mašinsku proveru na vašem računaru):**
   vaš lokalni Lean projekat uvozi `SerbianLaw` kao Lake zavisnost (šablon je u
   [sablon-predlog/](../sablon-predlog/)), pa lokalni `lake build` proverava da
   li predložena pravila poštuju ustavne i zakonske invarijante — ili daje
   **konkretan kontraprimer**.

## Korak po korak

1. **Preuzmite šablon** iz foldera [sablon-predlog/](../sablon-predlog/)
   (`lean-toolchain`, `lakefile.toml`, `Predlog.lean`).
2. **Instalirajte Lean 4** preko [elan-a](https://github.com/leanprover/elan)
   i proverite da osnovni primer radi:
   ```bash
   lake build
   ```
3. **Proverite važeće propise** (ručno na sajtu ili preko MCP servera) da biste
   videli na koje se odredbe predlog oslanja i koje su već formalizovane u
   `lean/SerbianLaw/`.
4. **Formalizujte numeričke i logičke odredbe predloga** u `Predlog.lean`:
   rokove, pragove, cenzuse, starosne granice, uslove i algoritme raspodele.
5. **Pokrenite `lake build` i proverite `#print axioms`:**
   - dokaz je valjan samo ako kompajlira bez grešaka i ako `#print axioms` ne
     prijavljuje `sorryAx` niti dodatne aksiome;
   - ako postoji kontraprimer (npr. rok ponovnog glasanja probija ustavnih 60
     dana ili prag stvara nemonotonost kao u `K-0006`), Lean će ga formalno
     potvrditi.

## Šta Lean proverava — a šta NE meri

Važno je jasno razgraničiti **tehničku konzistentnost** od **opšteg kvaliteta
zakona**:

- **Šta proverava Lean:** odsustvo kolizija sa Ustavom i višim zakonima u
  formalizovanim domenima (rokovi, pragovi, nadležnosti), odsustvo matematičkih
  anomalija (npr. nemonotonost u raspodeli mandata) i pravnih praznina u
  algoritmima (npr. nerešen poslednji mandat pri izjednačenom broju glasova).
  Postojanje i važenje citiranih odredbi proveravaju **MCP server** (alati
  `procitaj_odredbu`, `upucivanja`) i skripta `alati/proveri_reference.py`, ne sam Lean.
- **Zašto „procenat Lean-kompatibilnosti“ NIJE ocena kvaliteta zakona:**
  dobar zakon namerno koristi pravne standarde (*„opravdan razlog“*,
  *„savesnost i poštenje“*, *„u razumnom roku“*, *„srazmernost“*) koji sudu
  daju fleksibilnost u nepredviđenim situacijama. U tipičnom zakonu samo
  ~5–10% stavova je pogodno za formalizaciju. Procenat formalizovanih odredbi
  zato meri **pokrivenost formalizacije u bazi**, a ne kvalitet samog zakona.
- **Vernost prevoda (*faithfulness*):** Lean proverava da je *model*
  konzistentan, ali čovek (pravnik) mora da proveri da li napisani Lean kod
  zaista verno odražava tekst predloga zakona.
