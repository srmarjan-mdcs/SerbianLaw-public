# Dizajn: skaliranje MCP servera i pretrage na hiljade propisa

Status: predlog za diskusiju, 6. 12. 2026.  
Nadovezuje se na pilot (5 akata, 1.861 stav) i nalaze iz A/B eksperimenata
(Runda 1 i Runda 2).

## 0. Polazno pitanje

Kada korpus poraste sa 5 pilot akata na Talas 1 (~30 kičmenih zakona), sve
zakone (~1.865, ~560.000 stavova) i podzakonske akte (do ~20.120 akata,
~1,5 M stavova), **ne smemo da optimizujemo zakon po zakon**. Sve mere moraju
biti sistemske — na nivou indeksiranja, pretrage, MCP alata i automatske
kontrole kvaliteta u CI-ju.

Dobra vest: **nijedna mera u ovom dokumentu ne zahteva ponovno preuzimanje sa
PIS-a, ponovni PDF OCR, niti ponovno parsiranje (`alati/ingest.py`)**; svi
potrebni podaci (`oblast`, `glava`, `naslov`, `samostalni_glasnik`) već postoje
u kanonskom korpusu (`propisi/`).

---

## 1. Semantička pretraga i ograničenja Workera i D1

> **Odluka (10. 12. 2026):** za sve zakone uvedena je PCA projekcija binarnog
> indeksa (256 b = 32 B po stavu, format vektora 3): Hamming nad projekcijom →
> 2.000 kandidata → pun binarni iz D1 → 300 → int8. Za ~650.000 stavova ~21 MB
> u memoriji, odziv@10 0,955 naspram 0,959. Opcije ispod ostaju za ceo registar.
>
> **Dopuna (27. 12. 2026):** za ceo korpus (1,7 miliona stavova, ~58 MB) ostaje ista
> projekcija, a prvi korak bira 5.000 kandidata: od tačnih prvih 10 zadrži 96,7%
> (sa 2.000 zadrži 94,4%; `mcp/skripte/oceni_siroko.py`).
>
> **Mereno i odbačeno (27. 12. 2026), na 91 pitanju:**
> - ponovno ređanje modelom `bge-reranker-base` (rerank model sa Workers AI):
>   samo po njegovoj oceni tačna odredba je u prva 3 kod 59 umesto 67 pitanja; spojen sa
>   kosinusom daje 67–70, uz još jedan poziv modela po upitu;
> - poseban vektor za svaku tačku stava: u prvih 10 kod 74 umesto 73 (na 87 pitanja), a traži
>   višestruko više vektora.

### Problem na velikom korpusu
Trenutni podrazumevani režim (`SEMANTIKA = "d1"`) čuva binarne vektore
(128 B po stavu) u `vektori_blokovi` i učitava ih u memoriju Cloudflare
Workera radi Hamming pretrage, a zatim re-rankuje ~300 kandidata preko `int8`
vektora (1 KB po stavu).

| Obim korpusa | Stavova | Članova | Binarni vektori (stavovi) | Binarni vektori (članovi) |
|---|---:|---:|---:|---:|
| Pilot (5 akata) | 1.861 | 590 | 0,24 MB | 0,08 MB |
| Talas 1 (~30 zakona) | ~15.000 | ~4.500 | ~1,9 MB | ~0,6 MB |
| Svi zakoni (~1.865) | ~560.000 | ~150.000 | **~72 MB** | ~19 MB |
| Ceo registar (~20.120) | ~1,5 M | ~400.000 | **~192 MB** (prelazi limit) | ~51 MB |

Pored **RAM limita jednog Worker izolata (128 MB)**, još dva praktična
ograničenja dolaze pre ili zajedno sa njim:
- **Hladni start (cold start):** pri ~72 MB binarnih vektora svaki novi izolat
  mora da pročita ~2.200 blokova od po 32 KB iz D1 pre prvog odgovora (reda
  nekoliko sekundi), a izolati se recikliraju često. Ovo je praktična granica
  koja se udara i pre memorijskog limita.
- **Limit veličine jedne D1 baze (10 GB na Workers Paid planu):** ceo registar
  sa tekstom, FTS5 indeksom, `int8` vektorima (~1,5 GB samo za vektore stavova)
  i istorijskim verzijama verovatno će tražiti podelu na više D1 baza (npr.
  posebna baza za tekst/FTS i posebna za vektore ili podela po oblasti).

### Opcije za diskusiju

1. **Opcija A — Indeksiranje vektora po članu (umesto po stavu) + FTS po stavu:**
   - Smanjuje broj vektora ~3,5× (~150k za sve zakone ≈ 19 MB binarnih vektora).
   - Odluku vredi doneti **pre** masovne vektorizacije Talasa 2 (svih 1.865
     zakona), da se embedding ne računa dvaput.
   - *Rizik:* dugi članovi (npr. 10+ stavova) imaju „razvodnjen“ vektor.

2. **Opcija B — Dvostepena pretraga (O(1) RAM bez obzira na broj zakona):**
   - **Korak 1 (D1, <5 ms):** FTS5/BM25 (sa srpskim skraćivanjem) nad tekstom i
     naslovima akata/glava/članova i/ili pretraga nad **indeksom glava** (jedan
     vektor po glavi / tematskoj celini: ~10× više vektora nego akata, ~25 MB
     za ceo registar, ali tematski mnogo uži signal od prosečnog vektora celog
     zakona poput ZOO ili Zakona o radu).
   - **Korak 2 (Worker):** re-ranking samo top 200 kandidata po `int8` `bge-m3`
     vektorima iz D1.
   - *Prednost:* konstantna potrošnja memorije i brz hladni start i na 20.000
     akata, bez troška Vectorize-a.
   - *Rizik:* ako korisnik pita potpuno drugim rečima koje promaše FTS5 i
     vektor glave, korak 1 može propustiti odredbu.

3. **Opcija C — Hibrid po obimu / Vectorize:**
   - Do ~50.000 vektora (Talas 1 + početak Talasa 2): postojeći D1 binarni sken
     radi bez promena.
   - Iznad toga: prelazak na Opciju A, B ili D — ili Cloudflare Vectorize.
     Prema `proceni_kvote.py` (uz pretpostavku **30.000 upita/mes**), Vectorize
     za sve zakone košta ~\$1,71/mes po članu sa `bge-m3` (1.024 dim.), odnosno
     ~\$1,16/mes sa 768 dim. — **ali 768 dim. podrazumeva drugi model**
     (`embeddinggemma`, neizmeren na srpskom, što bi tražilo ponovno računanje
     svih vektora). Takođe, trošak Vectorize-a raste sa saobraćajem sajta
     (`upitne dimenzije = (upiti + uskladišteni vektori) × dimenzija`).

4. **Opcija D — Podela binarnog indeksa po oblasti na više Durable Object-a (DO):**
   - Svaki DO drži binarni indeks jedne oblasti (ili grupe oblasti) u memoriji.
     Upit bez filtera ide paralelno na sve delove, a sa filterom oblasti/akta
     samo na jedan.
   - *Prednost:* memorija po izolatu i hladni start ostaju mali, a kvalitet
     pretrage je identičan današnjem punom `bge-m3` skenu.
   - *Trgovina:* uvodi Durable Objects (koje server trenutno namerno izbegava
     radi jednostavnosti i dodatne cene za DO trajanje/zahteve), pa cenu treba
     uporediti sa Opcijom B i Vectorize-om.

**Otvoreno pitanje 1:** Da li za Talas 1 ostajemo na vektorima po stavu (uz
dodavanje `oblast` i `glava` u kontekst za embedding), a pre Talasa 2 (~1.865
zakona) izmerimo Opciju B (glave + FTS) naspram Opcije D (DO po oblasti)?

---

## 2. Bez ručnog `sinonimi.json` po svakom zakonu

Trenutni `mcp/podaci/sinonimi.json` (npr. `potpis → izjave birača`) bio je
koristan za pilot, ali ručno pisanje sinonima po zakonu ne skalira i uvodi šum
čim korpus obuhvati više pravnih oblasti (npr. elektronski potpis u ZOO / ZED).

### Predlog
1. **`sinonimi.json` ograničiti isključivo na opšte sistemske sinonime**
   (npr. `parlament → Narodna skupština`) ili po *oblasti*, nikako po
   pojedinačnim zakonima.
2. **Kontekstualno obogaćivanje pri indeksiranju (`izgradi_indeks.py`):**
   u tekst koji ide u `bge-m3` embedding za svaki stav/član uključiti
   `oblast`, `glava`, `naziv_akta`, `naslov_clana` i `samostalni_glasnik`
   (već postoji u `meta.json` i `clanovi.json`, bez ponovnog parsiranja).
3. **Srpsko skraćivanje (stemming) za FTS5:**
   zameniti grubo odsecanje poslednja 2 znaka (`len - 2`) pravilima za srpske
   padežne i glagolske nastavke (ili lakim determinističkim stemmer-om za
   srpski jezik) i uporediti `MRR` na zlatnom skupu u `oceni_lokalno.py`.
4. **Hipoteza za merenje — `hibrid` naspram `semanticki` na većem korpusu:**
   dosadašnje merenje na malom zlatnom skupu (12 upita, `bge-m3`) daje prednost
   čisto semantičkom režimu (`semanticki`: 12/12, MRR 0,61; `hibrid` sa
   `TEZINA_TEKSTA=0,15`: 11/12, MRR 0,50). Na većem korpusu (gde više zakona
   deli sličnu terminologiju) `hibrid` bi mogao bolje da skalira — ali promenu
   podrazumevanog režima treba vezati isključivo za merenje na proširenom
   zlatnom skupu iz tačke 4, a ne za pojedinačni primer iz P2.

**Otvoreno pitanje 2:** Da li pre promene podrazumevanog režima prvo proširiti
zlatni skup na Talas 1 i izmeriti `semanticki` vs `hibrid` sa različitim
težinama teksta?

---

## 3. Dinamičko pronalaženje akta i ušteda tokena u MCP-u

### Problem na 1.865+ zakona
U `mcp/src/mcp.ts` trenutno `UPUTSTVO` navodi svih 5 akata po ID-ju
(`ustav-rs, zinp, zli, zipr, zjbs`). Na hiljadama zakona to više ne može u
sistemsko uputstvo, a `akti()` bez filtera bi vratio stotine KB JSON-a.

### Predlog
1. **Pretraga u alatu `akti(upit?, oblast?, limit?)`:**
   FTS5 indeks nad nazivima, skraćenicama, oblastima i brojevima glasnika
   akata, sa podrazumevanim `limit=20`. Model jednim kratkim pozivom nalazi
   tačan ID zakona (npr. `akti(upit="radni odnosi")` → `zakon-o-radu`).
2. **Deduplikacija metapodataka akta u odgovorima `pretrazi`:**
   kada više rezultata potiče iz istog zakona, umesto ponavljanja punog
   `naziv_akta`, `glasnik`, `eli` i `url` uz svaki rezultat, izdvojiti mapu
   `akti: { <id>: { naziv, glasnik, eli, url } }` na vrhu odgovora (~30–40%
   manji JSON).
3. **Broj MCP alata (oprezno — meriti pre spajanja):**
   opisi alata se keširaju (`cache_read` je ~10% cene ulaznih tokena posle
   prvog poteza), pa smanjenje **veličine odgovora alata** (tačka 3.2 i budžet
   iz tačke 4) i broja poteza verovatno donosi mnogo više od spajanja alata,
   dok preterano spajanje čini alate manje jasnim za model. Eventualno spajanje
   (npr. `stanje_baze` + `akti`) raditi tek posle direktnog merenja
   `cache_creation` / `cache_read` udela.

**Otvoreno pitanje 3:** Da li je prihvatljivo da se u MCP odgovorima `pretrazi`
metapodaci akta deduplikuju u gornju mapu `akti` (uz zadržavanje punog oblika
po rezultatu na JSON API-ju `/api/v1/pretraga`)?

---

## 4. Automatska CI kapija za kvalitet i potrošnju

Umesto ručnog podešavanja po zakonima, uvesti automatsku regresionu proveru u
CI-ju (`provera.yml`):

1. **Zlatni skup po oblastima (`mcp/test/zlatni_upiti.json`):**
   pri dodavanju svake nove pravne oblasti (ne svakog pojedinačnog zakona)
   dodati 2–3 reprezentativna upita (cilj: 40–60 upita za ceo korpus).
2. **Pragovi u CI-ju:**
   - minimalni `Recall@10` i `MRR` na FTS / hibrid pretrazi (`oceni_lokalno.py`),
   - **budžet veličine MCP odgovora** (npr. tipičan `pretrazi` ≤ 10 KB,
     `kolizije` ≤ 4 KB, `procitaj_odredbu` za član ≤ 6 KB) kako nove izmene ne
     bi neprimetno povećale potrošnju tokena.

---

## 5. Uticaj na postojeće podatke i obradu

| Sloj | Ponovna obrada podataka? | Izmene koda / napomena |
|---|---|---|
| Preuzimanje sa PIS-a i PDF OCR (`<keš>/pis/`) | **Ne** | Potpuno nezavisno od indeksa i MCP-a |
| Kanonski korpus (`propisi/*/clanovi.json`, `meta.json`) | **Ne** | Svi metapodaci su već tu |
| D1 / FTS5 indeks (`mcp/skripte/izgradi_indeks.py`) | **Da (automatski)** | Gradi se za par sekundi u CI / `MCP deploy` |
| Vektori (`mcp/skripte/vektori_lokalno.py`) | **Samo ako se menja tekst za embedding ili jedinica (stav → član/glava)** | Odluku za tačke 1 i 2.2 doneti pre vektorizacije Talasa 2 |
| Worker (`mcp/src/*.ts`) | **Ne (podaci se ne obrađuju ponovo)** | **Da, izmene koda** za 1.B/1.D i 3.x (samo deploy) |

---

## 6. Skaliranje vremenske dimenzije i grafa upućivanja

Pored same pretrage, sa korpusom rastu još dve tabele u D1:

1. **Vremenska dimenzija (`verzije`, `istorija`, `vazi_li`):**
   - Kada se preuzmu istorijske verzije propisa sa PIS-a (Talas 5), svaki često
     menjan zakon može imati 10–30 verzija, što umnožava tabelu `verzije`
     (potencijalno više GB teksta).
   - **Mere:** (a) čuvati samo **izmenjene** odredbe po verziji (ne kopirati
     nepromenjene stavove za svaki novi glasnik), (b) obavezni indeks na
     `verzije(odredba_id, vazi_od)`, (c) `odredbe_fts` i vektori ostaju samo
     nad **važećim** tekstom (istorijske verzije se čitaju po `id` + `datum` u
     `procitaj_odredbu` / `istorija` / `razlika`), (d) razdvojiti istorijske
     verzije u zasebnu D1 bazu ako se približi limitu od 10 GB.

2. **Graf upućivanja (`upucivanja`):**
   - Na hiljadama zakona broj veza raste superlinearno, a opšti zakoni (ZUP,
     ZOO, Ustav) imaće hiljade dolaznih upućivanja.
   - **Mere:** (a) zadržati postojeće indekse (`upucivanja_izvor`,
     `upucivanja_cilj`, `upucivanja_cilj_clan`), (b) dodati paginaciju /
     grupisanje po aktu za dolazna upućivanja na „kičmene“ članove umesto
     slanja svih 200 redova odjednom, (c) u `upucivanja()` zameniti N+1 upite
     za `opis(id)` jednim grupnim `WHERE id IN (...)` upitom.
