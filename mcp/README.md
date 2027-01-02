# SerbianLaw MCP server (pilot)

Remote MCP server i JSON API nad kanonskim korpusom iz ovog repozitorijuma.
Radi na Cloudflare Workers (Workers Paid), sa D1 (SQLite + FTS5) za tekst,
važenje, upućivanja, pojmovnik i nalaze, i Vectorize + Workers AI (bge-m3)
za semantičku pretragu po stavu.

Server daje **činjenice sa citatima** (akt, član, stav, tačka, „Sl. glasnik
RS“, verzija teksta, PIS/ELI veza, sidro u `tekst.md`), ne tumači propise.
Svaki odgovor nosi **stanje baze**: datum ažuriranja i najnoviji broj
Službenog glasnika u korpusu.

Pilot: Ustav i četiri izborna zakona (5 akata, 590 članova, 1.861 stav).

## Alati (MCP) i rute (JSON API)

| MCP alat | API (`GET`) | Šta vraća |
|---|---|---|
| `stanje_baze` | `/api/v1/stanje` | datum ažuriranja, najnoviji Sl. glasnik u korpusu, stanje po aktu |
| `akti` | `/api/v1/akti` | spisak akata sa glasnicima i verzijom teksta |
| `pretrazi` | `/api/v1/pretraga?q=&akt=&rezim=&limit=&ceo_tekst=&vazenje=1&datum=` | semantički / FTS5 / hibrid (RRF), ćirilica/latinica, sa/bez dijakritika; ceo tekst prvih stavova, tačka koja odgovara upitu, važenje akata (MCP: 8 rezultata, ceo tekst 3; `limit` do 50 uz `ceo_tekst=0`) |
| `procitaj_odredbu` | `/api/v1/odredba?id=&datum=` (ili `akt`, `clan`, `stav`, `tacka`) | tekst + citat + važenje na datum (MCP podržava i grupno `ids` do 15 odredbi) |
| `vazi_li` | `/api/v1/vazi?id=&datum=` | na snazi / akt nije bio na snazi / tekst za datum nije u korpusu / nepoznato, sa izvorima datuma i odloženom primenom |
| `istorija` | `/api/v1/istorija?akt=` ili `?id=` | objavljivanja, stupanje na snagu (izvedeno iz teksta, sa izvorom), verzije odredbe |
| — | `/api/v1/razlika?id=&od=&do=` | razlika dve verzije odredbe po rečima |
| `upucivanja` | `/api/v1/upucivanja?id=&smer=` | odlazna i dolazna upućivanja (graf) |
| `upucivanja_izvodi` | `/api/v1/upucivanja-izvodi?akt=` (ili `id`, `akt`+`clan`) `&samo_shodno=1&cilj=&limit=` | na koje druge propise akt ili član upućuje: kratki izvodi grupisani po cilju, sa oznakom člana/stava i verzijom teksta (vidi niže) |
| `pojmovnik` | `/api/v1/pojmovi?q=` | definicije i skraćenice („u daljem tekstu“) |
| `kolizije` | `/api/v1/nalazi?id=&akt=&status=&izvor=` | Lean nalazi (sa teoremom) i heuristički kandidati (MCP podrazumevano `izvor=lean`, JSON API podrazumevano `svi`) |
| `proveri_formalno` | `/api/v1/formalno?id=` (ili `?akt=`) | Lean reference na odredbu ili ceo akt, dokazani nalazi i da li je dokaz vezan za aktuelni tekst |

`/` vraća stanje baze. MCP i API su javni: bez ključa važi 20/min po IP-u
(`RL_IP`) i zajednički dnevni plafon za sve anonimne (`ANONIMNI_DNEVNI_LIMIT`,
10.000; `"0"` vraća obavezan ključ). Lični API ključ
(`Authorization: Bearer <ključ>` ili `X-Api-Key`) daje 60/min i sopstvenu kvotu. API odgovori nose i
zaglavlja `x-baza-azurirana` i `x-baza-glasnik`.

MCP klijent (npr. Claude Code):

```bash
claude mcp add --transport http serbianlaw https://serbianlaw-mcp.lawgika.workers.dev/mcp
# sa ličnim ključem dodati: --header "Authorization: Bearer slk_..."
```

## Struktura

```
skripte/izgradi_indeks.py   korpus + Lean nalazi → build/korpus.sql (+ korpus.sqlite, stavovi.jsonl, statistika.json)
skripte/vektori.py          stavovi → Workers AI embedding → build/vektori.ndjson (za Vectorize)
skripte/izmene.py           razlika nove izgradnje i D1: upis samo izmenjenih akata
skripte/proceni_kvote.py    procena D1/Vectorize/Workers AI za ceo korpus prema cenovniku
skripte/oceni_pretragu.mjs  recall@10 i MRR na zlatnom skupu upita (test/zlatni_upiti.json)
skripte/novi_kljuc.mjs      novi API ključ (u bazu ide samo SHA-256)
skripte/test_lokalno.sh     ceo lokalni ciklus + integracioni testovi
src/index.ts                rutiranje, CORS, /mcp i /api/v1/*
src/mcp.ts                  MCP alati (stateless, createMcpHandler iz `agents`, bez Durable Objects)
src/upiti.ts                zajednička logika za MCP i API
src/pristup.ts              API ključevi, rate limit, dnevne kvote
sql/pristup.sql             šema baze serbianlaw-pristup
podaci/vazenje.json         datumi koje tekst ne daje sam (sa izvorom)
podaci/sinonimi.json        izrazi kojima se pita, a kojih nema u propisima („potpis“ → „izjave birača“)
src/sazmi.ts                sažimanje MCP odgovora (kratak citat, bez ponovljenih napomena)
```

Model podataka (D1 `serbianlaw-korpus`): `akti`, `glasnici` (objava,
stupanje na snagu, odložena primena), `odredbe` (član/stav/tačka),
`verzije` (tekst po verziji, `vazi_od`/`vazi_do`), `odredbe_fts` (FTS5 nad
normalizovanim tekstom), `upucivanja`, `pojmovi`, `nalazi`,
`nalazi_odredbe`, `lean_reference`, `meta` (stanje ažurnosti).

## Lokalni razvoj (bez Cloudflare naloga)

```bash
cd mcp
npm ci
npm run indeks           # build/korpus.sql
npm run db:lokalno       # lokalni D1 (miniflare)
npm run kljuc -- moj-kljuc 1000      # ispiše ključ i komandu za upis
npm run dev:lokalno      # http://localhost:8787 (bez Vectorize/AI: pretraga samo tekstualna)
npm run test:lokalno     # sve od nule + 20 integracionih testova
```

## Prijava, rate limit i budžet

* API ključevi: `slk_…`, u bazi `serbianlaw-pristup` samo SHA-256; opoziv
  `UPDATE kljucevi SET aktivan = 0 WHERE id = '…'`.
* Rate limit (Workers Rate Limiting binding, bez dodatne cene): 60/min po
  ključu, 20/min po IP-u za zahteve bez ključa ili sa pogrešnim ključem.
* Pristup bez ključa: svi anonimni zahtevi se broje pod `~anonimni` u
  `potrosnja`; plafon `ANONIMNI_DNEVNI_LIMIT` je manji od globalnog, pa
  anonimni saobraćaj ne može da potroši kvotu sajta i ličnih ključeva.
* Sajt (`sajt/`) zove API ključem sa id-jem `sajt` (`SAJT_KLJUC_ID`) preko
  Pages funkcije; za taj ključ limit je 30/min po posetiocu (`RL_SAJT`, IP iz
  zaglavlja `x-sajt-ip`), jer ga dele svi posetioci. Ključ je tajna na Pages-u
  i ne ide u pregledač.
* Dnevna kvota po ključu (`kljucevi.dnevni_limit`) i **globalni dnevni
  plafon** `GLOBALNI_DNEVNI_LIMIT` = 20.000 zahteva (UTC dan). Zahtevi
  Workera se dele sa ostalim Workerima na nalogu (whyat), a Workers Paid
  uključuje 10 M mesečno za ceo nalog; plafon drži ovaj server na najviše
  ~600.000 mesečno.
* Bez tajni u repou: `CLOUDFLARE_API_TOKEN` i `CLOUDFLARE_ACCOUNT_ID` su
  GitHub Secrets (environment `cloudflare`) ili promenljive na laptopu.
  ID-jevi D1 baza u `wrangler.jsonc` su javni identifikatori resursa.

## Merenje i kvote (Workers Paid, cene od 5. 12. 2026)

`python3 skripte/proceni_kvote.py` (izmereno na pilotu, ekstrapolacija za ceo korpus):

| Scenario | Stavova | D1 | Vectorize iznad kvote / mes |
|---|---|---|---|
| Pilot (izmereno) | 1.861 | 2,7 MB | $0 (1,9 M uskladištenih dim., ~33 M upitnih uz 30.000 upita) |
| Svi zakoni (~1.865) | ~560.000 | ~0,8 GB | po stavu bge-m3: **$5,82**; po članu bge-m3: $1,71; po članu 768 dim.: $1,16 |
| Ceo registar PIS (20.120 akata) | ~1,5 M | ~2,2 GB | po stavu: $15,63; po članu bge-m3: $4,82; po članu 768 dim.: $3,49 |

* **D1** staje u uključenih 5 GB u svim scenarijima (najveća baza 10 GB).
* **Vectorize** je usko grlo: uključeno je 10 M uskladištenih i 50 M upitnih
  dimenzija mesečno, a upitne dimenzije se računaju kao *(upiti + svi
  uskladišteni vektori) × dimenzija*, pa ceo indeks „košta“ jednom mesečno
  čim se pretražuje. Sa 1024 dimenzije u kvotu staje ~9.700 vektora.
* **Workers AI**: embedding svih zakona ~50.000 neurona jednokratno (~$0,44),
  pretraga ~1 neuron po upitu (10.000 dnevno je besplatno).

## Vektori sa laptopa (semantička pretraga bez Vectorize-a)

Podrazumevano (`SEMANTIKA = "d1"`) semantička pretraga ne koristi Vectorize.
Vektori stavova se prave lokalno istim modelom koji Worker koristi za upit
(BAAI/bge-m3 = `@cf/baai/bge-m3`), kvantizuju se i upisuju u D1:

* `vektori_blokovi`: PCA projekcija vektora na 256 bitova (32 B po stavu);
  Worker ih jednom učita u memoriju i Hamming rastojanjem bira 5.000 kandidata;
* `vektori_projekcija`: srednja vrednost i 256 PCA komponenti (za upit);
* `vektori`: pun binarni vektor (128 B, sužava kandidate na 300) i int8 vektor
  (1 KB) iz kog se računa konačni skor.

Za sve zakone (~650.000 stavova) indeks u memoriji je ~21 MB umesto ~83 MB sa
punim binarnim vektorom; odziv@10 naspram tačne pretrage 0,955 (puni binarni
0,959), meri `skripte/oceni_projekciju.py`. Za ceo korpus (1,7 miliona stavova)
indeks ima ~58 MB, a broj kandidata i prednost zakona (+0,02 na kosinus) izabrani
su na 91 pitanju iz raznih oblasti (`skripte/oceni_siroko.py`). `--proj-bitova 0` pravi stari
format bez projekcije. Stavovi se ugrađuju do 1.024 tokena (`MAX_TOKENA`).

```bash
cd mcp
pip install -r skripte/requirements-vektori.txt   # jednom (torch + sentence-transformers)
python3 skripte/izgradi_indeks.py
python3 skripte/vektori_lokalno.py                # keš po tekstu: sledeći put računa samo izmenjene stavove
python3 skripte/oceni_lokalno.py                  # kvalitet na srpskom: tekst / tačno / kvantizovano / hibrid
python3 skripte/oceni_siroko.py --bez-tacaka      # ceo korpus: da li odredbu gubi model, prvi korak ili redosled
python3 skripte/pun_d1.py serbianlaw-korpus build/vektori.sql --remote --vrati-na-gresku   # punjenje produkcije
```

`korpus.sql` (pun upis) ne briše tabele vektora, pa izgradnja korpusa ne briše vektore;
novi ili izmenjeni stavovi postaju semantički pretraživi posle sledećeg
pokretanja `vektori_lokalno.py`. Trošak: $0 mesečno (D1 i CPU u kvotama).
Za ceo registar (~1,5 M stavova) projekcija zauzima ~48 MB.
Poređenje sa Vectorize-om: `/api/v1/pretraga?...&vektori=vectorize`.

Izmereno na laptopu (Ryzen 7 4800H, GTX 1650 4 GB, bge-m3 float32, 1.849 stavova,
12 zlatnih upita):

| Režim | recall@10 | MRR |
|---|---|---|
| tekst (FTS5) | 6/12 | 0,38 |
| vektori, puni float32 | 12/12 | 0,61 |
| vektori, binarno + int8 (Worker) | 12/12 | 0,61 (99% istih rezultata kao float32) |
| hibrid, težina teksta 1 / 0,5 / 0,3 / 0,15 | 10 / 11 / 11 / 11 od 12 | 0,46 / 0,43 / 0,43 / 0,50 |

Zato je podrazumevani režim `semanticki` (`PODRAZUMEVANI_REZIM`), a hibrid
koristi težinu teksta 0,15. Brzina: 8,5 stavova/s na GTX 1650 (pilot ~3,5 min,
svi zakoni ~18 h jednokratno, posle toga samo izmenjeni stavovi); vektor upita
~45 ms. `--fp16` je na GTX 1650 sporiji (4,8 stavova/s, isti rezultati) jer
kartica nema tensor jezgra; ima smisla samo na novijim GPU-ovima.

### Stvarne životne situacije (1. 1. 2027)

`test/slucajevi.json` ima 24 situacije opisane svakodnevnim jezikom (rad, potrošači, porodica, nasleđe, dugovi,
stan, uprava, saobraćaj, krivica), sa svim odredbama koje tačan odgovor mora da sadrži (41), i tumačenjem sa
doslovnim citatima. Odredbe je birao Claude iz korpusa, a odgovore nije pregledao pravnik. Merenje nad produkcijom
(`skripte/oceni_slucajeve.py`):

| Kako asistent pita | Sve potrebno iz prvog poziva | Potrebnih odredbi |
|---|---|---|
| doslovno pitanje građanina (`upit`, 8 rezultata) | 4 od 24 | 13 od 41 |
| razloženo na pravna pitanja (`upiti`, po 5 rezultata) | 17 od 24 | 34 od 41 |

Razložena pitanja je pisao isti autor koji je birao odredbe, pa je drugi red gornja procena. Promašaji su uglavnom
susedni stavovi nađenog člana (rok, izuzetak) i kazne u dugim spiskovima prekršaja, pa uputstvo servera traži i da se
pre zaključka pročita ceo član. Citate proverava `testovi/test_slucajevi.py`: kad se citirana odredba izmeni, test pada.

## Deploy (tek posle review-a i merge-a)

Jednokratno, sa laptopa gde je `wrangler login` (ili sa tokenom):

```bash
cd mcp
npx wrangler d1 create serbianlaw-korpus      # ID upisati u wrangler.jsonc
npx wrangler d1 create serbianlaw-pristup     # ID upisati u wrangler.jsonc
# samo ako se Vectorize koristi za poređenje (i otkomentarisati "vectorize" u wrangler.jsonc):
npx wrangler vectorize create serbianlaw-stavovi --dimensions 1024 --metric cosine
npx wrangler vectorize create-metadata-index serbianlaw-stavovi --property-name akt --type string
```

Zatim GitHub → Settings → Environments → `cloudflare` → secrets
`CLOUDFLARE_API_TOKEN` (Workers Scripts Edit, D1 Edit, Vectorize Edit,
Workers AI Read) i `CLOUDFLARE_ACCOUNT_ID`, pa Actions → **MCP deploy** →
Run workflow (samo sa `main`). Prvi ključ: `npm run kljuc -- srdjan 2000` i
komanda sa `--remote` koju skripta ispiše. Na kraju:
`SERBIANLAW_URL=… API_KLJUC=… node skripte/oceni_pretragu.mjs` meri kvalitet
pretrage na srpskom (tekst / semantički / hibrid).

Punjenje D1 (`skripte/pun_d1.py`, i u workflow-u): `korpus.sql` za sve zakone
ima ~725 MB, a wrangler ne čita fajl veći od ~512 MB, pa se fajl deli na delove
od 50 MB i uvozi redom. Stare tabele se pre toga brišu jedna po jedna (velika, ako
`DROP` prekorači vreme D1, prvo se prazni u serijama), a deo koji padne ponavlja se
do 3 puta (D1 uvoz jednog fajla se ne primenjuje delimično; ako bi deo ipak bio
uvezen uprkos grešci, ponovljeni pokušaj pada na duplim ključevima i baza se vraća). Uvoz u celini nije atomski,
zato skripta pre punjenja beleži D1 Time Travel bookmark (u Summary pokretanja i
u `build/serbianlaw-korpus-povratak.txt`); ako neki deo padne, sa
`--vrati-na-gresku` vraća bazu na njega. Ručni povratak:
`npx wrangler d1 time-travel restore serbianlaw-korpus --bookmark=<bookmark>`.
Posle novog Workera (format vektora 3) semantička pretraga pada na tekstualnu
dok se ne učita novi `vektori.sql`.

### Izdanje korpusa: sajt, baza i vektori zajedno (`skripte/objavi.py`)

Nov korpus se objavljuje samo kao celo **izdanje**, sa laptopa (vektori se
računaju lokalno), da sajt, tekst u D1 i vektori nikad ne budu iz različitih
stanja. Sva tri nose isti `otisak_korpusa` (SHA-256 nad id-jem i tekstom svih
stavova, `skripte/otisak.py`): `meta` i `vektori_meta` u D1, `stanje.json` sajta,
a `/api/v1/stanje` vraća `otisak_korpusa`, `otisak_vektora` i `vektori_uskladjeni`.

```bash
cd mcp && npm ci
python skripte/objavi.py --suvo --python-vektori <python sa torch>   # samo izgradnja i provera
python skripte/objavi.py --python-vektori <python sa torch>          # produkcija, uz potvrdu
```

Redosled: izgradnja (indeks, vektori, sajt; otisci moraju biti isti) → R2 indeks → D1
bookmark → tekst i vektori u D1 → provera broja redova i otisaka u produkcijskoj bazi
→ Worker → Pages. Pages prebacuje na novu verziju tek kad je upload gotov. Ako
padne bilo šta posle bookmark-a, D1 se vraća na bookmark, a Worker na prethodnu
verziju, pa ostaje celo staro izdanje. Na kraju skripta čeka da sajt i API
pokažu novi otisak (Worker kešira stanje do 5 min).

**U D1 se upisuju samo izmenjeni akti** (`skripte/izmene.py`). D1 naplaćuje upisane
redove iznad 50 M mesečno ($1 po milionu, i svaki red indeksa se broji), a pun upis
korpusa je više miliona redova po objavi. Zato baza nosi otisak svakog akta po tabeli
(`otisci_akata`, `otisci_vektora`); objava ih pročita, uporedi sa novom izgradnjom i
napiše `build/korpus-izmene.sql` i `build/vektori-izmene.sql` samo za ono što se
razlikuje. Jedinica je akt: izmena jednog člana ponovo upisuje redove tog akta, u
tabelama u kojima se nešto promenilo. `odredbe.rb` i `vektori.ord` zavise samo od id-ja
akta i mesta u aktu, pa nov akt ne pomera ostale.

Cela baza se upisuje samo kad nema otiske (prva objava posle ove izmene), kad se
promeni `SEMA` u `izgradi_indeks.py` ili `vektori_lokalno.py`, ili sa `--puna`. Nova
tabela u šemi mora da se doda i u `izmene.KORPUS` (proverava `testovi/test_izmene.py`),
a promena kvantizacije vektora traži nov `FORMAT` u `vektori_lokalno.py`.

Kad se menja format vektora, a nov Worker čita i stari (kao 3 → 4), pre objave pokrenuti
**MCP deploy** sa korakom `samo-worker`. `objavi.py` puni D1 pre Workera, pa bi stari Worker
do kraja objave na hladnim izolatima padao na tekstualnu pretragu.

Zato **MCP deploy** u Actions više ne puni D1 (samo Worker i šema pristupa), a
**Sajt deploy** se ne pokreće sam na push: ručno pokretanje odbija sajt čiji
otisak nije isti kao u produkcijskoj bazi.

## Potrošnja tokena (MCP)

A/B merenje 6. 12. 2026. (Opus, Claude Code, 24 upita): sa MCP-om 24/24
tačnih, bez 14/24, ali upit sa MCP-om ~2,7× skuplji. Svaki potez modela
ponovo čita ceo kontekst (sistemski prompt, opise alata, sve dosadašnje
odgovore alata), pa cenu određuje **broj poteza × veličina odgovora**. Zato:

* `pretrazi` u jednom pozivu vraća ceo tekst najboljih stavova, tačku koja
  odgovara upitu i važenje akta, da ne trebaju `procitaj_odredbu` i `istorija`;
* MCP odgovori su sažeti (`src/sazmi.ts`): kratak citat (id, oznaka, glasnik,
  ELI, PIS veza), bez ponovljene napomene i skora, JSON bez uvlačenja; puni oblik
  i dalje daje JSON API;
* opisi alata i uputstvo su kraći.

## Upućivanja: puni tekst ili izvodi

Za pitanje „na koje druge zakone upućuje akt i za šta“ postoje dve putanje.
Podrazumevana se ne menja; `upucivanja_izvodi` je dodatna, optimizovana opcija.

| | `upucivanja` + `procitaj_odredbu` / `pretrazi` (podrazumevano) | `upucivanja_izvodi` (optimizovano) |
|---|---|---|
| Šta vraća | graf upućivanja sa brojem člana (odlazna i dolazna); tekst se čita posebno | jednu rečenicu po upućivanju (do 280 znakova), grupisano po cilju, uz oznaku člana i stava, `shodno` i verziju teksta akta |
| Opšta upućivanja bez broja člana („zakon kojim se uređuje parnični postupak“) | nisu u grafu; model ih traži tekstualnom pretragom i čita cele stavove | obuhvaćena (izdvaja se iz teksta pri upitu) |
| Dolazna upućivanja (ko upućuje na ovaj akt) | da | ne |
| Obim | jedna odredba po pozivu | ceo akt, član ili stav u jednom pozivu |
| Veličina odgovora | ceo tekst stava po pogotku | za ceo ZIO 35 izvoda, ~6 KB teksta |

Prednosti izvoda: manje poteza i manje tokena za iscrpna pitanja o
upućivanjima, svaki izvod nosi tačan citat (član, stav), a grupisanje po cilju
je već urađeno.

Mane i ograničenja:

* Izdvajanje je pravilima (regex), ne razumevanjem teksta: hvata „zakon /
  propis / uredba / pravilnik kojim se uređuje …“ i „Zakon o …“. Ne hvata
  upućivanja bez tih reči (npr. „prema pravilima upravnog postupka“) ni „u
  skladu sa zakonom“ bez naziva.
* Naziv cilja je normalizovan iz teksta („zakon kojim se uređuje parnični
  postupak“), ne razrešen na akt u korpusu; `cilj_akt` je popunjen samo kad se
  naziv „Zakon o …“ tačno poklapa sa aktom u korpusu.
* Izvod je jedna rečenica: uslovi iz susednih rečenica ili stavova se ne vide.
  Za tumačenje ili doslovan citat celog stava treba `procitaj_odredbu({ ids })`.
* Rep naziva se seče na „i odredbe ovog zakona“, „ako“, „osim“ i sl.; gde u
  izvornom tekstu nedostaje zarez, naziv cilja može biti predugačak (izvod je i
  tada tačan).

### A/B merenje (runda 6, 21. 12. 2026)

Pitanje: „Na koje druge zakone upućuje Zakon o izvršenju i obezbeđenju za shodnu
primenu, i za koja pitanja? Navedi tačne citate.“ Po 2 pokretanja po grani, isti
model i podešavanja kao u rundi 5; modelu nije sugerisano koju akciju da koristi.
Grana A je sa MCP serverom, grana B bez njega (pretraga i čitanje veba).

| | A, runda 5 (bez akcije) | A, runda 6 (sa akcijom) | B, runda 6 |
|---|---|---|---|
| Cena po pokretanju | $0,54 i $0,46 | $0,38 i $0,29 | $0,29 i $0,31 |
| Ukupno tokena | 208k i 172k | oko 91k | 69k i 89k |
| Trajanje | oko 20 s | 20 i 21 s | 139 i 132 s |
| Tri ključne odredbe (čl. 4 st. 4, 39, 426) | da | da, oba puta | da, oba puta |

- A je oba puta sam izabrao `upucivanja_izvodi` (odgovor 2,0 KB) i cena je pala
  za 30–37 %, a tokeni za oko polovinu.
- Model je posle izvoda ipak pretraživao „shodno“ (odgovor 33 KB, oko trećine svih
  bajtova koje je A dobio), tj. izvodi ga nisu ubedili da je spisak potpun. Ostatak
  uštede je u toj proveri.
- Tačnost je proverena prema ključu za tri izričite odredbe o shodnoj primeni;
  slepa ocena celih odgovora nije rađena. B je u jednom ponavljanju dodao i duži
  spisak neposrednih upućivanja koja nisu shodna primena, A ih je pominjao kratko.

## Ograničenja pilota

* Korpus ima samo prečišćeni tekst zaključno sa poslednjim glasnikom;
  `vazi_li` zato za ranije datume kaže „tekst za datum nije u korpusu“ umesto
  da nagađa. Istorija po odredbi dolazi sa ranijim verzijama sa PIS-a.
* Datumi objave za 35/2024, 47/2026 i za ZJBS nisu u `meta.json`. Kad tekst
  ne daje datum stupanja na snagu, indeks uzima datum od kog PIS primenjuje
  verziju teksta sa tom izmenom (`registar/akti.jsonl`, polje `verzije`) i to
  navodi kao izvor. Gde se datum iz teksta i PIS razlikuju (osnovni tekstovi
  izbornih zakona: 5. 2. prema tekstu, 8. 2. 2022. prema PIS-u), izvor navodi oba.
* Odložena primena se prepoznaje iz odredbe o stupanju na snagu; dok ne
  počne, `vazi_li` upozorava da je u korpusu već novi tekst tih odredbi.
* Upućivanja su izvučena pravilima; nerazrešena (spoljni akti, raniji
  članovi) su označena.
* Kvalitet pretrage je izmeren na malom zlatnom skupu (12 upita, vidi
  tabelu iznad); pre skaliranja skup treba proširiti upitima iz drugih oblasti.
