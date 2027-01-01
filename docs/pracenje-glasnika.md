# Praćenje Službenog glasnika i verzije članova

`alati/prati_glasnik.py` nalazi nove brojeve „Službenog glasnika RS“ i upisuje izmene kao nove verzije.
Pokreće se nedeljno, komandom `/prati-glasnik` u Claude sesiji
([.claude/commands/prati-glasnik.md](../.claude/commands/prati-glasnik.md)), jer isti PR traži i ocenu novih
kandidata kolizija.

## Kako se nalaze izmene

Sadržaj brojeva elektronskog glasnika nije deo besplatnog dela PIS-a, ali besplatni **registar važećih
propisa** uz svaki akt navodi sve brojeve u kojima je objavljen. Zato se svež popis registra (412 zahteva, oko
45 min pri 1 zahtevu na 5 s) poredi sa `registar/pis/popis.jsonl`, koji je stanje do kog je korpus obrađen:

| Razlika u popisu | Šta se radi |
|---|---|
| akt ima nov broj glasnika | nova verzija: tekst se preuzima, raniji tekst izmenjenih članova ide u `istorija.json` |
| nov zakon | ulazi u korpus (ili u `registar/izostavljeni-akti.json`, sa razlogom) |
| nov podzakonski akt | ulazi u korpus; samo u registar ide akt čiji tekst ne može da se razloži (npr. samo PDF) |
| akt je nestao iz registra | `status` postaje „nije u registru važećih propisa“; tekst ostaje |
| akt samo u PDF-u | navodi se u izveštaju |

**Usklađeni iznosi.** Nove dinarske iznose poreza i naknada Vlada objavljuje u Glasniku, PIS ih unese u prečišćen
tekst zakona, ali taj broj ne doda među izmene akta, pa ih popis ne pokazuje. Zato se tekst propisa koji na početku
imaju napomenu o usklađivanju (dvanaest u korpusu 1.1.2027) preuzima pri svakom praćenju. Kad se iznosi promene, verzija
akta ostaje ista, a raniji tekst u `istorija.json` dobija oznaku kao „92/2023, iznosi pre 134/2026“.

Akt čiji tekst nije preuzet, nije ažuriran ili ne može da se razloži **čeka**: korpus se ne menja, a njegov
red u popisu ostaje star, pa ga sledeće praćenje ponovo nalazi. Pojedinačni akti koji ne ulaze u registar
važećih propisa (npr. rešenja o imenovanju) se ne prate.

`GET REG latestActs` (akti poslednjeg broja, 1 zahtev) služi samo za proveru da li ima novog broja.
Prazna lista (viđena posle prekida rada PIS-a) znači da odgovor nije poznat, pa odlučuje pun popis.

Izveštaj svakog praćenja je u `registar/pracenje/<datum>.md` i `.json`.

## Verzije članova

`clanovi.json` je uvek najnoviji prečišćeni tekst, i kad izmena još nije stupila na snagu (PIS objavljuje
prečišćen tekst odmah po objavi). `istorija.json` pored njega čuva verzije akta sa intervalima
`[vazi_od, vazi_do)` i raniji tekst samo izmenjenih i izostavljenih članova; opis formata je u
`alati/istorija.py`. Datumi su iz istorije verzija u PIS-u (`GetLawActTimeline`). Iz toga indeks puni tabelu
`verzije`, a sajt („Tekst na dan“, „Uporedi verzije“) i API (`odredba`, `vazi`, `istorija`, `razlika`) je čitaju.

`registar/izmene-clanova.json` beleži koji je broj Glasnika menjao svaki član menjanih zakona, iz napomena koje PIS
stavlja ispod izmenjenih članova („*Službeni glasnik RS, broj 75/2014“). Iz toga se zna od kog dana važi današnji
tekst člana i kad raniji tekst nemamo: član Zakona o radu koji izmena iz 2025. nije dirala ima poznat tekst i na dan u
2020. godini. Pravila i oprez (izmene bez oznake, nejasne oznake) su u `alati/izmene_clanova.py`; praćenje glasnika
registar dopunjava samo, a pun upis je `python3 alati/izmene_clanova.py <keš>/pis/tekstovi`.

Ograničenja:

- Tekst ranijih verzija PIS ne daje bez pretplate, pa istorija počinje od stanja korpusa sa brojem 120/2026.
- Ako je akt između dva praćenja menjan više puta, tekst međuverzije se ne može dobiti
  (`"preuzeta": false`); za taj period se odgovara da tekst nije poznat. Zato praćenje treba da bude redovno.
- Obrisani stav, tačka ili član ima `nema_od`, dan od kog ga pouzdano nema u aktu; posle tog dana ostatak člana
  se čita normalno, a tokom nepoznate međuverzije se odgovara da tekst nije poznat.
- Verzija je na nivou adrese: kad se umetne nov stav, sledeći stavovi menjaju broj, pa se vode kao izmenjeni.
- Odložena primena pojedinih članova unutar jedne izmene nije u intervalima; vidi `odlozena_primena` u API-ju.
