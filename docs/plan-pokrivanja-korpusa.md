# Plan: otkrivanje i pokrivanje celog korpusa propisa

Status: predlog, 5. 12. 2026. Nastavlja se na pilot (Ustav + 4 izborna zakona)
i prati dogovorenu arhitekturu iz [arhitektura.md](arhitektura.md).

## 0. Ukratko

1. **Prvo popis, pa tekstovi.** Pre masovnog preuzimanja pravi se
   *registar akata* (`registar/akti.jsonl`): jedan red po propisu, sa ELI
   oznakom, vrstom, donosiocem, istorijom Sl. glasnika, statusom važenja i
   vezama (menja / prestaje da važi / odluka Ustavnog suda). Registar je
   „spisak onoga što treba pokriti“ i meri napredak.
2. **Tri izvora, jedan registar.** Pravno-informacioni sistem (PIS) je
   primarni izvor (zvaničan, ELI, besplatan registar i tekstovi važećih
   propisa). Sadržaji brojeva Sl. glasnika daju potpun tok novih akata.
   paragraf.rs služi samo za unakrsnu proveru (uzorak teksta, popis akata),
   ne kao izvor teksta za korpus.
   Razlike među izvorima idu na ručni pregled.
3. **Talasi po prioritetu.** (1) ~30 „kičmenih“ zakona koje svi ostali
   koriste (ZUP, ZOO, KZ, ZKP, ZPP, Zakon o radu …), (2) svi ostali matični
   zakoni, (3) uredbe i podzakonski akti uz zakone iz talasa 1–2,
   (4) ostali podzakonski akti i akti nezavisnih regulatora, (5) istorijske
   verzije.
4. **Automatizovan tok** preuzmi → normalizuj → parsiraj → proveri → PR, sa
   determinističkim parserom (kao u pilotu) i kontrolama kvaliteta koje
   blokiraju loše parsirane akte umesto da ih tiho prime.
5. **Nedeljno praćenje Sl. glasnika** (zakazani posao) otvara jedan PR sa
   svim brojevima glasnika iz protekle nedelje: novi akti, izmene,
   prestanci važenja, Lean reference koje su postale ZASTARELE. Ako tekst
   upućuje na akt koji još nije u korpusu, taj akt se automatski preuzima.
6. **Lean ostaje selektivan:** za svaki akt automatski se generiše samo
   metapodatak (rang, važenje) za pravila *lex superior/specialis/posterior*;
   sadržinska formalizacija ide na rokove, pragove, iznose, nadležnosti,
   uslove i algoritme obračuna. Procena: 5–10 % stavova.
7. **Obim (procena, potvrđuje se popisom):** oko 1.000 matičnih zakona,
   nekoliko hiljada zakona o potvrđivanju međunarodnih ugovora, 5.000–10.000
   republičkih podzakonskih akata. Reda veličine 150.000 članova samo u
   zakonima.

**Status mrežnog pristupa (5. 12. 2026):** GitHub Actions ima pristup svim
izvorima (detalji u odeljku 3.4 i [izvori-pis.md](izvori-pis.md)).

## 1. Polazno stanje

| | Pilot |
|---|---|
| Akti | 5 (Ustav, ZINP, ZLI, ZIPR, ZJBS) |
| Članova / stavova / tačaka | 590 / 1.861 / 423 |
| Izvorni tekst | 429 KB (prosečno ~86 KB po aktu) |
| Ceo korpus u repou | 1,7 MB |
| Izvor | PIS (`alati/izvori/pis_tekst.py`); do 5. 12. 2026 paragraf.rs, zamenjeno |
| Parser | `alati/ingest.py`, deterministički, proveren u CI |
| Lean | hijerarhija i kolizija, izborno pravo, rokovi, D'Hondt; 5 nalaza |

Šta pilot ne pokriva, a celom korpusu treba: tabele, prilozi i obrasci
(pravilnici), formule, alineje sa crticama, ćirilični izvorni tekst, akti bez
podele na članove (neke odluke i rešenja), odložena primena pojedinih
odredbi, automatsko preuzimanje.

## 2. Šta je „korpus“ (obuhvat)

**U obuhvatu:**

| Vrsta | Donosilac | Rang (Ustav čl. 194–195) | Napomena |
|---|---|---|---|
| Ustav, ustavni zakon | Narodna skupština | 1 | gotovo |
| Potvrđeni međunarodni ugovori | NS (zakon o potvrđivanju) | 2 | u početku samo metapodaci + tekst zakona, bez dubokog parsiranja ugovora |
| Zakoni (matični) | NS | 3 | jezgro |
| Zakoni o izmenama i dopunama | NS | 3 | ne kao zasebni akti u korpusu, već kao verzije matičnog zakona (+ njihovi samostalni članovi, kao u pilotu) |
| Autentična tumačenja | NS | 3 | vezuju se za tumačeni član |
| Poslovnik i odluke NS | NS | — | samo opšti akti |
| Uredbe, odluke Vlade (opšte) | Vlada | 4 | |
| Pravilnici, naredbe, uputstva | ministarstva, organi uprave | 5 | najbrojnija grupa |
| Opšti akti nezavisnih organa | NBS, RATEL, REM, AERS, KHoV … | 5 | važno za privredu |
| Odluke Ustavnog suda | Ustavni sud | — | menjaju važenje odredbi; obavezno u modelu važenja |

**Van obuhvata u prvoj fazi** (registar ih beleži, tekst se ne obrađuje):
pojedinačni akti (rešenja o imenovanju i sl., koja su većina sadržaja
glasnika: npr. broj 43/2026 ima 47 akata, od toga 32 rešenja), pokrajinski
propisi (Sl. list APV), lokalni propisi, sudska praksa, kolektivni ugovori.

## 3. Otkrivanje: kako dolazimo do potpunog popisa

### 3.1 Izvori i njihove uloge

| Izvor | Šta daje | Uloga | Ograničenja |
|---|---|---|---|
| **PIS** (pravno-informacioni-sistem.rs, JP „Službeni glasnik“, osnov u Zakonu o objavljivanju zakona i drugih propisa i akata, „Sl. glasnik RS“, br. 45/13) | Registar važećih propisa i tekstovi važećih propisa (besplatno), ELI oznaka za svaki akt, veze ka izmenama, prečišćenim tekstovima i odlukama Ustavnog suda | **Primarni izvor** registra i teksta | Sajt je JavaScript aplikacija (podaci se učitavaju iz pozadinskog API-ja koji treba mapirati); elektronski glasnik i arhiva pre registra su plaćeni |
| **Sadržaji brojeva Sl. glasnika** (PIS; paragraf.rs/glasila, stranica po broju od 2020) | Potpun spisak svih akata objavljenih u svakom broju | Tok novih akata (praćenje) i retroaktivna izgradnja grafa izmena | Samo naslovi; na paragraf.rs bez linkova ka tekstovima |
| **paragraf.rs** | Prečišćeni tekstovi, besplatan pristup tekstu većine propisa | Samo unakrsna provera teksta i popisa | Nezvaničan; proveriti uslove korišćenja i robots.txt pre masovnog preuzimanja (vidi 3.5) |
| **parlament.gov.rs** | Doneti zakoni po sazivu, predlozi zakona; statistika (3.899 zakona objavljeno 1991–2025) | Kontrola potpunosti za zakone | Ne prati važenje |
| **srbija.gov.rs** (sednice Vlade) | Usvojene uredbe i odluke | Kontrola potpunosti za akte Vlade | |
| **ustavni.sud.rs** | Odluke o neustavnosti/nezakonitosti | Prestanak važenja odredbi | |

### 3.2 Model registra

`registar/akti.jsonl`, jedan JSON objekat po aktu:

```json
{
  "eli": "/eli/rep/sgrs/skupstina/zakon/2022/14/…",
  "id": "zakon-o-izboru-narodnih-poslanika",
  "alias": ["zinp"],
  "naziv": "Zakon o izboru narodnih poslanika",
  "vrsta": "zakon",
  "donosilac": "Narodna skupština",
  "rang": 3,
  "oblast": ["izbori"],
  "glasnik": [{"broj": "14/2022", "uloga": "osnovni"}, {"broj": "47/2026", "uloga": "izmene"}],
  "status": "važeći",
  "vazenje": {"stupanje_na_snagu": "2022-02-12", "prestanak": null},
  "veze": [{"tip": "zamenio", "akt": "…"}, {"tip": "osnov", "akt": "…", "clan": "…"}],
  "izvori": {"pis": "…", "paragraf": "…"},
  "pokrivenost": "tekst+struktura"
}
```

`pokrivenost` ima vrednosti `samo-registar` → `tekst` → `tekst+struktura`
→ `lean-delimicno`, pa je napredak merljiv jednim upitom.

**Identifikatori.** Kratki ID iz pilota (`zinp`) ne skalira na hiljade
akata. Predlog: ELI je trajni ključ; čitljiv ID je slug naziva (uz sufiks
godine ako se ponavlja); kratki ID-ovi iz pilota ostaju kao `alias`, pa se
postojeće reference u Lean-u ne lome.

### 3.3 Postupak popisa

1. **Mapiranje PIS API-ja.** Otvoriti PIS u pregledaču, zabeležiti pozive
   koje JavaScript aplikacija šalje (pretraga registra, detalji akta,
   tekst), i napisati adapter `alati/izvori/pis.py`. Cilj: listanje celog
   registra važećih propisa po vrsti i donosiocu, sa ELI oznakama.
2. **Popis iz PIS registra** → prva verzija `registar/akti.jsonl`.
3. **Unakrsna provera:** spisak zakona sa parlament.gov.rs i indeks propisa
   sa paragraf.rs mapiraju se na registar (po nazivu + glasniku).
   Neupareni akti idu u `registar/za-pregled.jsonl`.
4. **Graf izmena iz sadržaja glasnika:** naslovi tipa „Zakon o izmenama i
   dopunama Zakona o X“ razrešavaju se na matični akt X; „Zakon o
   prestanku važenja …“ i završne odredbe („danom stupanja na snagu ovog
   zakona prestaje da važi …“) daju veze `prestaje`. Ovim se proverava i
   status `važeći` iz PIS-a.
5. **Izveštaj o pokrivenosti** (`alati/pokrivenost.py`): koliko akata po
   vrsti, koliko obrađeno, koliko na pregledu. Ulazi u README.

### 3.4 Mrežni pristup

**Stanje 5. 12. 2026:** GitHub Actions pristupa svim izvorima, a novo okruženje agenta ima dozvoljene domene PIS-a, paragraf.rs i slglasnik.com. Detalji i mapa PIS servisa: [izvori-pis.md](izvori-pis.md).

Iz okruženja u kome agent radi, proksi odbija pristup domenima
`pravno-informacioni-sistem.rs`, `paragraf.rs`, `parlament.gov.rs`,
`slglasnik.com` (proveren je HTTP odgovor 403 „no rule or network setting
allows this host“). Tri moguća rešenja, redom preporuke:

1. **Preuzimanje u GitHub Actions** (preporuka): zakazani workflow
   (`.github/workflows/preuzimanje.yml`) preuzima i commit-uje u granu, pa
   otvara PR. Runneri imaju otvoren internet; mrežna politika agenta nije
   bitna, a sve je auditabilno u git istoriji. Treba proveriti da PIS ne
   blokira IP adrese van Srbije.
2. **Dozvoliti domene u mrežnoj politici okruženja** (podešavanja okruženja
   Claude Code na webu). Najjednostavnije za interaktivni rad.
3. **Lokalno preuzimanje** na računaru korisnika (Remote Control): srpska
   IP adresa, bez troška runnera. Razmatra se za masovni popis (procena
   25.000–40.000 zahteva, odnosno 35–55 h pri 1 zahtevu na 5 s; svi zakoni
   oko 8 h). Zato skripta za preuzimanje mora da se pokreće jednom komandom
   i da nastavi posle prekida ili uspavanog laptopa (keš + stanje na disku).

### 3.5 Pravni okvir preuzimanja

Zakoni, drugi propisi i službeni materijali nisu predmet autorskog prava
(Zakon o autorskom i srodnim pravima, čl. 6), ali baza podataka i uređivački
rad izdavača (prečišćeni tekst, napomene) mogu biti zaštićeni. Zato:
PIS je primarni izvor teksta za korpus; paragraf.rs se koristi samo za
unakrsnu proveru (pojedinačni zahtevi po pravilima iz 3.6, uz poštovanje
robots.txt, bez preuzimanja napomena izdavača). Ako bi paragraf.rs ikada
trebalo da postane izvor teksta, to je posebna odluka korisnika uz proveru
uslova korišćenja ili dozvolu izdavača. Svaki `meta.json` i dalje beleži izvor i
sha256, kao u pilotu.

### 3.6 Pažljiv automatski pristup (da nas ne blokiraju)

Sav pristup ide kroz jedan zajednički modul (`alati/izvori/http.py`), tako da
se pravila ne mogu zaobići u pojedinačnim adapterima:

- **robots.txt se poštuje:** čita se pre prvog zahteva prema domenu i
  kešira se; zabranjene putanje se ne preuzimaju, a `Crawl-delay` se
  primenjuje ako postoji.
- **Ograničen ritam po domenu:** najviše jedan zahtev istovremeno prema
  domenu, sa pauzom od najmanje 5 s (dogovoreno: 1 zahtev na 5 s po sajtu) i nasumičnim odstupanjem. Masovni popis
  (talas 0) se razvlači na više dana umesto da se završi za nekoliko sati.
- **Dnevni budžet zahteva** po domenu (npr. 500–1.000). Kad se potroši, posao
  staje i nastavlja sledećeg pokretanja od mesta gde je stao.
- **Bez ponovnog preuzimanja nepromenjenog:** sirovi odgovori se keširaju sa
  `ETag`/`Last-Modified`; ponovni zahtevi su uslovni (`If-None-Match`,
  `If-Modified-Since`), a nedeljni posao preuzima samo akte koje sadržaj
  novih brojeva glasnika označi kao promenjene.
- **Povlačenje pri znacima opterećenja:** na 429, 503 ili isteku vremena
  pauza se eksponencijalno povećava i poštuje se `Retry-After`. Posle
  nekoliko uzastopnih grešaka posao za taj domen staje do sledećeg
  pokretanja i to se navodi u izveštaju. Nema zaobilaženja blokade (rotacija
  IP adresa, lažni User-Agent i sl.).
- **TLS:** za slglasnik.com i propisi.pravno-informacioni-sistem.rs, koji
  ne šalju međusertifikat, koristi se `certs/sectigo-dv-r36.pem` (PR 3)
  dodat u SSL kontekst. Provera sertifikata se nikad ne isključuje.
- **Iskren User-Agent** sa imenom projekta i linkom ka repozitorijumu, bez
  ličnih podataka.
- **Rad van radnog vremena** (noću i vikendom po beogradskom vremenu).
- **Jedan izvor po aktu:** isti akt se ne preuzima paralelno sa PIS-a i sa
  paragraf.rs; paragraf.rs se koristi samo za unakrsnu proveru uzorka.
- **Ako za masovno preuzimanje treba dogovor,** pitamo izdavača (JP
  „Službeni glasnik“, Paragraf Lex) za dozvolu ili izvoz podataka, umesto
  da povećavamo ritam.

## 4. Redosled i prioriteti

Kriterijumi za prioritet, po težini: (a) koliko drugih propisa upućuje na
akt (izračunava se iz teksta posle talasa 2, dotle procena), (b) opštost:
procesni i sistemski zakoni koji se primenjuju shodno, (c) učestalost
izmena, (d) vrednost za korisnika (pretraga, tumačenje), (e)
formalizabilnost za Lean.

| Talas | Sadržaj | Okvirno akata | Cilj talasa |
|---|---|---|---|
| 0 | Pristup izvorima, registar, generalizacija parsera | ceo registar (samo metapodaci) | znamo šta postoji |
| 1 | „Kičma“: Zakon o opštem upravnom postupku, Zakon o upravnim sporovima, Zakon o državnoj upravi, Zakon o Vladi, Zakon o Narodnoj skupštini, Zakon o Ustavnom sudu, Zakon o objavljivanju zakona …, Zakon o lokalnoj samoupravi, Zakon o uređenju sudova; Zakon o obligacionim odnosima, Zakon o osnovama svojinskopravnih odnosa, Porodični zakon, Zakon o nasleđivanju, Zakon o radu; Krivični zakonik, ZKP, Zakon o prekršajima, ZPP, Zakon o izvršenju i obezbeđenju, Zakon o vanparničnom postupku; Zakon o privrednim društvima, Zakon o poreskom postupku i poreskoj administraciji, Zakon o porezu na dohodak građana, Zakon o PDV, Zakon o budžetskom sistemu, Zakon o javnim nabavkama; Zakon o slobodnom pristupu informacijama, Zakon o zaštiti podataka o ličnosti | ~30 | jezgro pojmova i rokova; prve kolizije *lex specialis* (ZUP ↔ posebni postupci) |
| 2 | Svi ostali važeći matični zakoni | ~1.000 | kompletan zakonski nivo |
| 3 | Uredbe Vlade i podzakonski akti doneti na osnovu zakona iz talasa 1–2 (veza preko „na osnovu člana …“ u uvodu) | 2.000–4.000 | provera „podzakonski akt u granicama ovlašćenja“ |
| 4 | Ostali podzakonski akti, opšti akti nezavisnih regulatora, zakoni o potvrđivanju ugovora (tekst) | ostatak | potpunost |
| 5 | Istorijske verzije (unazad do 2006. za zakone, po potrebi dalje) | sve izmene | upit „šta je važilo na dan X“ |

Talasi 2 i 3 mogu da teku paralelno po oblastima (npr. jedna oblast nedeljno
prolazi i pregled kvaliteta).

## 5. Automatizacija preuzimanja i parsiranja

### 5.1 Tok

```
izvori (PIS / paragraf / glasnik)
  → alati/izvori/<izvor>.py     preuzimanje + keš sirovog odgovora (HTML/JSON/PDF), sha256
  → alati/ingest_pis.py         direktno parsiranje PIS HTML/DOM strukture (naslovi, članovi, tabele, prilozi, redakcijske napomene)
                                bez prethodnog spljoštavanja u čist `.txt` (čuva se i originalno pismo)
  → alati/ingest.py             parser teksta iz PIS-a (izvorni.txt → clanovi.json + tekst.md)
  → alati/proveri_kvalitet.py   kontrole (5.2); akt koji padne ide u za-pregled, ne u korpus
  → git grana + PR po talasu/oblasti (ili po broju glasnika)
```

Parser ostaje deterministički (isti ulaz → isti izlaz), što CI već proverava.
LLM se ne koristi za sam tekst propisa, već samo za: razrešavanje teško
čitljivih struktura uz obavezan ručni pregled, klasifikaciju oblasti, i
predlog kandidata za kolizije.

### 5.2 Kontrole kvaliteta (za svaki akt)

- numeracija članova je neprekinuta (uz dozvoljene sufikse 12a, 12b) i
  odgovara poslednjem članu u izvoru;
- svaki blok izvornog teksta završio je u tačno jednom elementu (nema
  izgubljenog teksta: zbir dužina ≈ dužina izvora);
- broj članova isti u dva izvora kad postoje oba (PIS i paragraf);
- glasnik iz zaglavlja teksta = glasnik u registru;
- reference „člana N. stav M. ovog zakona“ pokazuju na postojeći element;
- „zlatni“ testovi: 20–30 ručno proverenih akata različitih tipova, čiji
  izlaz se ne sme menjati bez namere.

### 5.3 Skladištenje

Procena: ~1.000 zakona × ~100 KB izvornog teksta ≈ 100 MB; sa podzakonskim
aktima 0,5–1 GB ako se dupliraju izvedeni fajlovi. Zato za fazu posle pilota:
- **u git-u se ne commit-uju izvedeni prikazi (`tekst.md`)** na skali od
  hiljada akata — generišu se po potrebi iz `clanovi.json` (u pilotu ostaju
  radi lakog pregleda);
- sirovi preuzeti fajlovi (HTML/PDF) idu u keš van repoa (artefakt ili
  objektno skladište), a indeks za pretragu (SQLite FTS / vektori) se gradi
  u CI i ne commit-uje;
- **izdvajanje korpusa u zaseban repo `SerbianLaw-korpus`** (kao git submodul
  ili spoljni izvor) radi se **pre talasa 2**, da istorija Lean koda i alata
  ostane brza i mala.

Struktura direktorijuma ostaje kao u pilotu (`propisi/<vrsta>/<oblast>/<akt>/`),
s tim da `oblast` dolazi iz fiksne liste od ~25 oblasti (po klasifikaciji
PIS registra kad se mapira), da se ne bi menjala putanja akta.

## 6. Verzionisanje i praćenje Sl. glasnika

### 6.1 Vremenski model

Za svaku verziju akta i, kad se razlikuje, za pojedinu odredbu čuvaju se tri
datuma: objava, stupanje na snagu (obično osmi dan), početak primene
(odložena primena je česta, naročito u poreskim i procesnim zakonima).
Odluka Ustavnog suda je događaj koji odredbi zatvara važenje. Osnova modela
već je uvedena: vremenska osa je kalendarski `Datum`; `Vazenje` po odredbi
nosi objavu (glasnik + datum), stupanje na snagu, opcioni početak primene i
prestanak (`Osnove/Kolizija.lean`), a identitet broja glasnika (`Glasnik`) je
odvojen od datuma objave (`Objava`, `Osnove/Glasnik.lean`). Primer iz korpusa:
odložena primena izmena ZINP 47/2026 od 1. 1. 2028. (`Kolizije/Pilot.lean`).

### 6.2 Verzije u repou

- `propisi/…/<akt>/` je uvek važeća verzija (kao sada);
- umesto kopiranja punog `clanovi.json` za svaki glasnik (što kod zakona sa
  20–30 izmena višestruko uvećava repo), istorijske verzije se prate na
  **nivou pojedinačne odredbe** (temporalni intervali `vazi_od` / `vazi_do`
  po ugledu na Akoma Ntoso `temporalGroup`) i/ili se indeksiraju u SQLite
  artefakt direktno iz git istorije po glasnicima;
- `meta.json → sluzbeni_glasnik` ostaje istorija, sa datumima iz 6.1.

### 6.3 Nedeljno praćenje

Zakazani posao (GitHub Actions cron, jednom nedeljno, npr. ponedeljkom
ujutru), koji obrađuje sve brojeve objavljene od prethodnog pokretanja:

1. pročitaj spisak brojeva glasnika; za svaki novi broj preuzmi sadržaj;
2. klasifikuj svaki akt: novi opšti akt / izmena (razreši matični akt) /
   prestanak važenja / odluka Ustavnog suda / pojedinačni akt (samo zapis
   u registar);
3. za izmenu: preuzmi novi prečišćeni tekst; ako još nije objavljen,
   označi akt kao `izmena-objavljena-precisceni-tekst-ceka` i proveri ga
   ponovo sledeće nedelje;
4. **dohvatanje upućenih akata:** u svakom novom ili izmenjenom tekstu
   razreši upućivanja na druge akte (pun naziv, „Sl. glasnik RS“, br. …,
   „zakon kojim se uređuje …“, „na osnovu člana … Zakona o …“). Svaki
   upućeni akt koji nije u korpusu preuzima se i obrađuje u istom
   pokretanju (sa ograničenjem dubine, npr. 2 nivoa, da jedan akt ne povuče
   ceo korpus odjednom); neprepoznata upućivanja idu u
   `registar/za-pregled.jsonl`;
5. pokreni ingest, kontrole i `proveri_reference.py`;
6. otvori jedan PR „Sl. glasnik RS, nedelja GGGG-Wnn (br. N–M)“ sa: spiskom
   akata po broju, diff-om po članovima, novopreuzetim upućenim aktima,
   Lean referencama koje su postale ZASTARELE i novim kandidatima za
   kolizije.

Učestalost: 110–160 brojeva godišnje (2–3 nedeljno), oko 110 zakona
godišnje (1991–2025 prosek 111), pa je nedeljni PR obima koji čovek može da
pregleda.

Isto pravilo dohvatanja upućenih akata važi i u talasima 1–4: kad obrađeni
akt upućuje na akt koji nije indeksiran, on ulazi u red za obradu bez obzira
na talas.

## 7. Šta ide u Lean

### 7.1 Automatski za svaki akt

Iz registra se generiše `lean/SerbianLaw/Registar/*.lean`: identitet, rang,
donosilac, vremensko važenje i veze (izmene, prestanak, odluke US). To je
dovoljno da pravila *lex superior → specialis → posterior* iz
`Osnove/Kolizija.lean` rade nad celim korpusom bez ručnog rada.

### 7.2 Selektivna sadržinska formalizacija

| Tip odredbe | Primer | Zašto |
|---|---|---|
| Rokovi | ZUP rokovi za odlučivanje, žalbu; zastarelost; rokovi u ZPP/ZKP | najčešći izvor stvarnih kolizija (*lex specialis* prema ZUP-u) |
| Pragovi i iznosi | poreske stope, pragovi PDV, pragovi javnih nabavki, kazne | proverljivo brojevima, menja se često |
| Uslovi (pravo na …) | izborno pravo, uslovi za penziju, uslovi za dozvole | Ustav ↔ zakon ↔ pravilnik, kao u pilotu |
| Nadležnosti | ko donosi akt, ko odlučuje u postupku | provera „u granicama ovlašćenja“ za podzakonske akte |
| Algoritmi obračuna | obračun poreza na dohodak, raspodela mandata | izvršive specifikacije sa testovima |
| Definicije pojmova | „povezano lice“, „preduzetnik“ u raznim zakonima | različite definicije istog pojma su česta skrivena kolizija |

Ne formalizuju se: načelne i deklarativne odredbe, odredbe sa
neodređenim pravnim pojmovima bez jasnih kriterijuma („opravdani razlozi“),
organizacione odredbe bez posledica.

Procena: 5–10 % stavova ima smisla formalizovati; u talasima 1–2 to je
nekoliko hiljada stavova, pa se radi po temama koje pokreću kolizije, a ne
akt po akt. Tok: LLM predlaže Lean skicu vezanu za `id` + `verzija`,
čovek pregleda, CI proverava build i `proveri_reference.py`.

### 7.3 Kolizije na nivou korpusa

Korak 1 (kandidati) se proširuje sa ključnih reči iz pilota na:
- **razrešavanje upućivanja** („u skladu sa zakonom kojim se uređuje …“,
  „shodno se primenjuju odredbe …“) u graf veza; potreban je i za pretragu;
- **rečnik definicija** po aktu i poređenje definicija istog pojma;
- **strukturne signale**: „izuzetno od“, „ako ovim zakonom nije drukčije
  određeno“ (eksplicitni *lex specialis*);
- **podzakonski akt ↔ ovlašćenje**: pravilnik se poredi sa članom zakona na
  osnovu kog je donet;
- **semantičku pretragu** (vektorski indeks po stavu) za iste teme sa
  različitim brojevima.

Korak 2 (Lean ili pravna ocena) ostaje kao u pilotu, uz registar nalaza.

## 8. Procena obima

| Stavka | Procena | Osnov |
|---|---|---|
| Zakoni objavljeni 1991–2025 | 3.899 (uključuje izmene i potvrđivanja ugovora) | statistika Narodne skupštine |
| Važeći matični zakoni | ~900–1.100 | procena, potvrđuje se u talasu 0 |
| Zakoni o potvrđivanju međunarodnih ugovora | nekoliko hiljada | procena |
| Republički podzakonski akti (važeći) | 5.000–10.000 | procena |
| Članova u zakonima | ~100.000–150.000 | ~120 članova po zakonu (pilot) |
| Veličina korpusa u git-u | 0,3 GB (zakoni) do ~1 GB (sa podzakonskim) | pilot: ~86 KB izvornog teksta po aktu |
| Novih brojeva glasnika godišnje | 110–160 | pregled brojeva 2020–2026 |
| Lean-formalizabilnih stavova | 5–10 % | procena po tipovima iz 7.2 |

Okvirni redosled rada (svaka faza završava se PR-om i izveštajem o
pokrivenosti):

| Faza | Isporuka | Okvirno trajanje |
|---|---|---|
| 0a | Pristup izvorima (Actions ili mrežna politika), adapter za PIS | 1 nedelja |
| 0b | Registar svih važećih propisa + izveštaj o pokrivenosti | 1–2 nedelje |
| 0c | Generalizovan parser + kontrole kvaliteta + vremenski model | 1–2 nedelje |
| 1 | Talas 1 (~30 zakona) + prve kolizije ZUP ↔ posebni zakoni | 2 nedelje |
| 1b | Nedeljno praćenje glasnika i dohvatanje upućenih akata u produkciji | 1 nedelja |
| 2 | Svi matični zakoni, po oblastima | 4–8 nedelja |
| 3–4 | Podzakonski akti | 2–4 meseca |
| 5 | Istorijske verzije | po potrebi |

Trajanja su procena za rad agenta uz povremen ljudski pregled; najveća
nepoznanica je kvalitet izvora (PIS API, tabele i prilozi u pravilnicima).

## 9. Rizici

| Rizik | Uticaj | Mera |
|---|---|---|
| PIS nedostupan automatizovanom pristupu ili blokira strane IP adrese | nema zvaničnog izvora | lokalno preuzimanje sa PIS-a; paragraf.rs kao izvor teksta samo uz odluku korisnika i dozvolu izdavača |
| Uslovi korišćenja paragraf.rs ne dozvoljavaju masovno preuzimanje | gubitak unakrsne provere | PIS primarno; provera uzorkom ručno |
| Prečišćeni tekst kasni za izmenom | korpus privremeno zastareo | status „čeka prečišćeni tekst“; primena izmena iz samog zakona o izmenama kao kasniji korak |
| Tabele, prilozi, obrasci, formule | loše parsiranje pravilnika | prilozi kao zasebni elementi; kontrole kvaliteta; ručni pregled |
| Odložena primena i prelazne odredbe | pogrešan odgovor „šta važi danas“ | tri datuma po odredbi (6.1) od talasa 0 |
| Odluke Ustavnog suda | korpus prikazuje neustavnu odredbu kao važeću | praćenje odluka US u nedeljnom poslu |
| Veličina repoa | sporo kloniranje | sirovi fajlovi van git-a; izdvajanje korpusa u submodul |

## 10. Odluke koje su potrebne od korisnika

1. **Mrežni pristup:** GitHub Actions (preporuka) ili dozvola domena u
   mrežnoj politici okruženja (ili oba).
2. **paragraf.rs:** dogovoreno – samo za unakrsnu proveru; izvor teksta je PIS.
3. **Obuhvat podzakonskih akata:** svi republički (preporuka, kroz talase
   3–4) ili samo oni uz prioritetne zakone.
4. **Pokrajinski i lokalni propisi:** van obuhvata za sada (preporuka).

## 11. Sledeći konkretni koraci

1. PR: `alati/izvori/http.py` + `alati/izvori/pis.py` (po pravilima iz 3.6, uz
   `certs/sectigo-dv-r36.pem`) i `registar/akti.jsonl` za sve važeće zakone +
   `alati/pokrivenost.py`.
2. PR: direktan HTML/DOM parser `alati/ingest_pis.py`, kontrole kvaliteta i
   zlatni testovi (vremenski model sa tri datuma i parcijalni poredak hijerarhije
   su već uvedeni u `Osnove/`).
3. **Vertikalni presek pre masovnog unosa:** Talas 1 (~30 kičmenih zakona,
   počevši od ZUP-a + 2–3 posebna postupka i njihovih pravilnika), graf
   upućivanja, SQLite FTS pretraga i prve realne *lex specialis* (ZUP ↔
   poseban zakon) i *ultra vires* (zakon ↔ pravilnik) provere u Lean-u.
4. PR: nedeljno praćenje glasnika i dohvatanje upućenih akata.
5. Tek nakon potvrđenog toka na vertikalnom preseku: izdvajanje korpusa u
   zaseban repo i talasi 2–4.

## Izvori

- Statistika Narodne skupštine o broju objavljenih zakona:
  https://www.parlament.gov.rs/national-assembly/national-assembly-in-numbers/number-of-laws-published-in-the-official-gazette-of-the-republic-of-serbia.2027.html
- Opis PIS-a, ELI i uslova pristupa (Publications Office EU, forum službenih
  glasila): https://op.europa.eu/en/web/forum/srbija-serbia
- ELI registar EU, Srbija: https://eur-lex.europa.eu/eli-register/serbia.html
- Pregled brojeva Sl. glasnika RS (paragraf.rs):
  https://www.paragraf.rs/glasila/rs/sluzbeni-glasnik-republike-srbije.html
- NALED, Regulatorni indeks Srbije 2025/26 (kašnjenje podzakonskih akata):
  https://naled.rs/htdocs/Files/21141/RIS_izvestaj_2025_2026.pdf
