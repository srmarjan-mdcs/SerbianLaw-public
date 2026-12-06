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

## 1. Semantička pretraga i RAM ograničenje Workera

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

Limit memorije jednog Cloudflare Worker izolata je **128 MB**. Već iznad
~50.000–100.000 stavova pun sken binarnih vektora u RAM-u postaje usko grlo
(cold-start učitavanje iz D1 + CPU vreme po upitu), a na celom registru prelazi
limit memorije.

### Opcije za diskusiju

1. **Opcija A — Indeksiranje vektora po članu (umesto po stavu) + FTS po stavu:**
   - Smanjuje broj vektora ~3,5× (~150k za sve zakone ≈ 19 MB binarnih vektora).
   - Odluku vredi doneti **pre** masovne vektorizacije Talasa 2 (svih 1.865
     zakona), da se embedding ne računa dvaput.
   - *Rizik:* dugi članovi (npr. 10+ stavova) imaju „razvodnjen“ vektor.

2. **Opcija B — Dvostepena pretraga (O(1) RAM bez obzira na broj zakona):**
   - **Korak 1 (D1, <5 ms):** FTS5/BM25 (sa srpskim skraćivanjem) i/ili
     pretraga nad *indeksom akata* (1 vektor po aktu: 20.120 × 128 B = 2,5 MB)
     sužava prostor na top 10–20 akata ili top 200 kandidata stavova.
   - **Korak 2 (Worker):** re-ranking samo tih kandidata po `int8` `bge-m3`
     vektorima iz D1.
   - *Prednost:* konstantna potrošnja memorije i na 20.000 akata, bez troška
     Vectorize-a.
   - *Rizik:* ako korisnik pita potpuno drugim rečima koje promaše FTS5 i
     vektor naslova akta, korak 1 može propustiti odredbu.

3. **Opcija C — Hibrid po obimu:**
   - Do ~50.000 vektora (Talas 1 + prvi deo Talasa 2): postojeći D1 binarni
     sken radi bez promena.
   - Iznad toga: prelazak na Opciju A ili B (ili Vectorize po članu 768 dim.,
     ~$1,16/mes za sve zakone prema `proceni_kvote.py`).

**Otvoreno pitanje 1:** Da li za Talas 1 ostajemo na vektorima po stavu (uz
dodavanje `oblast` i `glava` u kontekst za embedding), a dvostepenu pretragu
(Opcija B) pripremimo pre Talasa 2 (~1.865 zakona)?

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
4. **Podrazumevani režim `hibrid` (RRF: FTS5 + `bge-m3`):**
   A/B eksperiment je pokazao da čisto `semanticki` bez filtera akta i dalje
   zna da stavi sličan stav iz drugog zakona ispred tačnog pogotka (P2:
   `zinp/cl-72/st-1` ispred `zipr/cl-14/st-1`). Kada korpus poraste, `hibrid`
   bolje balansira značenje i tačne termine.

**Otvoreno pitanje 2:** Da li prebaciti podrazumevani `PODRAZUMEVANI_REZIM` na
`hibrid` čim se izmeri `oceni_pretragu.mjs` sa pravim `bge-m3` vektorima posle
PR #7/#11?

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
3. **Smanjenje broja MCP alata (10 → 7–8):**
   svaki alat nosi svoju JSON šemu u *svakom* potezu modela. Razmotriti
   spajanje retko pozivanih alata (npr. `stanje_baze` + `akti`, ili
   `proveri_formalno` unutar `kolizije`).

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

| Sloj | Potrebna ponovna obrada? | Napomena |
|---|---|---|
| Preuzimanje sa PIS-a i PDF OCR (`<keš>/pis/`) | **Ne** | Potpuno nezavisno od indeksa i MCP-a |
| Kanonski korpus (`propisi/*/clanovi.json`, `meta.json`) | **Ne** | Svi metapodaci su već tu |
| D1 / FTS5 indeks (`mcp/skripte/izgradi_indeks.py`) | **Da (automatski)** | Gradi se za par sekundi u CI / `MCP deploy` |
| Vektori (`mcp/skripte/vektori_lokalno.py`) | **Samo ako se menja tekst za embedding ili jedinica (stav → član)** | Zato odluku za tačke 1 i 2.2 doneti pre vektorizacije Talasa 2 |
| Worker kod (`mcp/src/*.ts`) | **Ne** | Samo deploy |
