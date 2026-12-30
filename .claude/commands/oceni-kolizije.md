---
description: Oceni kandidate kolizija (korak 1b) posle ažuriranja korpusa
---

Oceni kandidate kolizija koji nemaju važeću ocenu. Radi se lokalno, posle svakog ažuriranja korpusa;
CI (`provera.yml`) pada ako je ovaj korak preskočen za nove ili izmenjene kandidate.

1. Osveži kandidate i pripremi parove:
   ```
   python3 alati/kandidati_kolizija.py
   python3 alati/kandidati_korpus.py
   python3 alati/kandidati_podzakonski.py
   python3 alati/oceni_kandidate.py pripremi --najvise 200
   ```
2. Pročitaj `kolizije/rad/za-ocenu.jsonl`. Svaki red je jedan par: `id`, `odnos` (vertikalni = Ustav ↔ zakon ili zakon ↔ podzakonski akt,
   horizontalni = zakon ↔ zakon), `signal` (šta je pretraga našla) i odredbe `a` i `b` (akt, brojevi Sl. glasnika,
   član, stav, naslov člana, tekst).
3. Za svaki par napiši jedan red u `kolizije/rad/ocene.jsonl` (JSON, bez drugog teksta):
   ```
   {"id": "H-…", "ocena": "…", "pravilo": "…", "obrazlozenje": "…", "formalizabilno": true}
   ```
   - `ocena`:
     - `kolizija`: obe odredbe uređuju ISTO pitanje za ISTE subjekte i situacije, a propisuju nešto nespojivo
       (npr. različit rok za istu radnju istog organa; jedna dopušta, a druga zabranjuje isto ponašanje),
       i nijedno pravilo kolizije to ne razrešava očigledno;
     - `razlika-dopustena`: isto pitanje, ali razliku razrešava pravilo (*lex specialis*: poseban zakon za posebnu
       oblast; *lex posterior*: noviji akt; *lex superior*: viši akt; izričit izuzetak ili upućivanje);
     - `nije-ista-materija`: odredbe samo liče po formulaciji, a uređuju različite postupke, organe, subjekte ili
       predmete (najčešći slučaj; npr. rok za žalbu u dva različita upravna postupka), ili je signal lažan jer
       su odredbe usklađene (podzakonski akt ponavlja zakon drugim rečima).
     Budi strog: `kolizija` samo kada bi primena jedne odredbe na istu činjenicu značila kršenje druge.
     **Podzakonski akt ↔ zakon**: pre ocene `kolizija` pročitaj ceo član oba akta i potraži u zakonu odredbu koja baš
     to pitanje uređuje (pretraga često upari sličan, ali pogrešan član). Nije kolizija: kraći rok organu u okviru
     zakonskog „najkasnije“, iznos iznad zakonskog minimuma, povoljnije pravo zaposlenog, izričito ovlašćenje
     donosiocu, ograda „ako zakonom nije drukčije određeno“. Jeste: kraći rok za žalbu ili prigovor, kraći rok
     obvezniku nego što daje zakon, duži rok organu od zakonskog, donja granica ispod zakonske.
     **Dodatni uslov u nižoj normi** (Ustav ili opšti zakon ne pominje uslov koji niža norma uvodi): razlikuj
     uslov koji *oduzima ili sužava* pravo (neko ko ga po višoj normi ima, po nižoj ga uopšte nema) od uslova koji
     samo određuje *gde, kada ili kako* se pravo ostvaruje (prebivalište u jedinici čiji se organi biraju,
     nadležnost, rok, postupak). Za drugu vrstu proveri da li ga viša norma sama predviđa ili upućuje na zakon
     (npr. čl. 176 st. 1 Ustava: lokalnu samoupravu ostvaruju građani; čl. 52 st. 3: izborno pravo se štiti u skladu
     sa zakonom); ako da, ocena je `razlika-dopustena` sa pravilom `lex superior` i navodom te odredbe, a ne
     `kolizija`. Samo uslov koji pravo oduzima može biti `kolizija` sa višom normom.
   - `pravilo`: `lex superior`, `lex specialis`, `lex posterior`, `izuzetak` ili `nijedno`.
   - `obrazlozenje`: jedna ili dve rečenice na srpskom (latinica), sa oznakama odredbi (npr. „čl. 19 st. 2 Zakona o …“). Svaki par se ocenjuje pojedinačno, bez šablona: `upisi` odbija obrazloženje koje se (bez brojeva, navoda i zagrada) javlja više od 3 puta u bazi.
     Prikazuje se na sajtu kao „LLM ocena“.
   - `formalizabilno`: `true` ako se razlika svodi na brojeve, rokove, pragove ili iznose koje Lean može da uporedi.
   - opciono `"model"`: model kojim radiš (npr. `claude-opus-5-5`).
4. Upiši i proveri:
   ```
   python3 alati/oceni_kandidate.py upisi kolizije/rad/ocene.jsonl
   python3 alati/oceni_kandidate.py stanje
   ```
   Ako `stanje` kaže da još parova čeka ocenu, ponovi od koraka 1 (`pripremi`) dok ne bude 0.
5. Osveži Lean module (bez LLM-a): `python3 alati/lean_brojcani.py && python3 alati/lean_nadleznosti.py`. Ako stav sadrži
   više vrednosti u istom kontekstu, granica se bira ručno u `kolizije/granice-izbor.json` (vrednost mora da postoji u tekstu).
   Za signal `nadleznost`: organ istog tela (ministar i ministarstvo, savet komisije i komisija) nije razlika, a
   `formalizabilno: true` ide samo kad su organi zaista različiti.
6. Commit `kolizije/ocene-llm.json`, `kolizije/lean-brojcani.json` i `lean/SerbianLaw/Kolizije/Brojcani.lean` zajedno sa izmenom korpusa (`kolizije/rad/` ne ide u git).
