# Izvori: pristup i mapa PIS servisa

Rezultat probe pristupa (`.github/workflows/proba-pristupa.yml`,
`alati/izvori/proba_pristupa.py`), 5. 12. 2026. Runner GitHub Actions je u
SAD (Microsoft AS8075).

## Dostupnost

| Izvor | Iz GitHub Actions | Napomena |
|---|---|---|
| www.pravno-informacioni-sistem.rs (PIS) | ✅ 200 | Vue SPA; podaci preko zasebnih API servisa (dole) |
| propisi.pravno-informacioni-sistem.rs (propisi na engleskom) | ⚠️ TLS greška | server ne šalje međusertifikat (Sectigo DV R36); treba ga dodati u CA bundle |
| pravno-informacioni-sistem.gov.rs | ❌ DNS | domen ne postoji; ispravan je `.rs` |
| www.paragraf.rs | ✅ 200 | propisi, glasila, pojedinačni propisi |
| www.parlament.gov.rs | ✅ 200 | doneti zakoni |
| www.slglasnik.com | ⚠️ TLS greška | isti problem sa međusertifikatom |
| www.srbija.gov.rs, www.ustavni.sud.rs | ✅ 200 | |

Zaključak: GitHub Actions ima pristup svim izvorima koji su nam potrebni, a
geografsko blokiranje nije primećeno.

## robots.txt

- **PIS:** samo `Allow: /eli/rep/*` i `Allow: /SLGlasnikPortal/eli/rep/*`,
  bez zabrana. ELI putanje su izričito namenjene automatskom pristupu.
  API poddomeni (`reg.`, `slgl.`, `di.` …) nisu još provereni.
- **paragraf.rs:** zabranjeni su `/pdf/`, `/obrasci/`, `/arhiva_*` i interni
  delovi; `/propisi/` i `/glasila/` su dozvoljeni. Ima sitemap
  (`sitemap-1.xml`, `sitemap-2.xml`), koji je dobar izvor popisa.
- **parlament.gov.rs:** za istraživačke crawlere `Crawl-delay: 10`.

## PIS: arhitektura

Početna strana učitava konfiguraciju iz `/bandleportalconf.txt` (base64
JSON), koja daje osnovne adrese servisa:

| Servis | Adresa | Sadržaj |
|---|---|---|
| REG | `https://reg.pravno-informacioni-sistem.rs/api/` | **registar i tekstovi važećih propisa** |
| SLGL | `https://slgl.pravno-informacioni-sistem.rs/api/` | elektronski Službeni glasnik, ELI razrešavanje |
| DI | `https://di.pravno-informacioni-sistem.rs/` | pretraga (registar, arhiva glasnika, sudska praksa) |
| REGULATIONS | `https://regulations.pravno-informacioni-sistem.rs/api/` | propisi grada Beograda |
| SP | `https://sp.pravno-informacioni-sistem.rs/api/` | sudska praksa |
| MML | `https://mml.pravno-informacioni-sistem.rs/api/` | mišljenja, modeli, literatura |
| PPP | `https://ppp.pravno-informacioni-sistem.rs/api/` | posebni programski paketi |
| FP | `https://fp.pravno-informacioni-sistem.rs/api/` | statičke stranice |
| CODEBOOK | `https://codebook.pravno-informacioni-sistem.rs/api/` | šifarnici |
| KCPROXY | `https://kcproxy.pravno-informacioni-sistem.rs/api/` | prijava korisnika (ne koristimo) |

ELI šablon (iz koda aplikacije):
`/eli/{nivo}/{vrsta_glasila}/{donosilac}/{vrsta_dokumenta}/{godina}/{broj}/{redni_broj}/`,
npr. `/eli/rep/sgrs/skupstina/zakon/2013/45/4`.

### Putanje važne za korpus (REG)

Putanje su izvučene iz JavaScript koda. Parametri i oblik odgovora tek
treba da se provere.

| Putanja | Verovatna namena |
|---|---|
| `regAreas?parentId=` | stablo oblasti registra |
| `GetSubareaTree?subareaId=`, `HasChildActs?subareaId=`, `lawsAndSubareas/` | podoblasti i akti u njima → **popis** |
| `standardSearch/filter` | pretraga registra |
| `GetLawActViewByGuid?guid=`, `viewAct/`, `viewDoc?uuid=` | tekst akta |
| `GetLawActTimeline?guid=` | **istorija verzija** akta |
| `GetEliInfoByGuid?guid=`, `GetEliMetadata?versionGuid=` | ELI i metapodaci verzije |
| `GetGlobalActReferencesByLawActId?lawActId=` | **upućivanja** na druge akte |
| `actIdCard?actId=` | „lična karta“ akta (metapodaci) |
| `prilozi/` | prilozi (tabele, obrasci) |
| `GeneratePrimaryWordDocument?lawActId=` | izvoz u Word |

DI: `REG/advancedSearch`, `REG/export/advancedSearch`, `REG/GetRegActs?areaId=`
(akti po oblasti). SLGL / portal: `prins/number/find/`, `prins/latestActs`,
`Prins/GetAllPrinsNumbers/…`, `prins/GetEliInfoById?id=`,
`prins/GetEliMetadata?lawAdActId=`, `Prins/GetGlobalActReferencesByLawAdActId?lawActId=`
(sadržaj brojeva glasnika i najnoviji akti, za **nedeljno praćenje**).

Potpun spisak je u logu probe i u artefaktu `proba-pristupa`
(`pis_api_kandidati_*.txt`, `pis_konfiguracija.json`).

## Provereno 5. 12. 2026 (adapter `alati/izvori/pis.py`)

Sve putanje ispod su javne (bez prijave) i vraćaju 200. API poddomeni
(`reg.`, `di.`) nemaju robots.txt (404), pa nema zabrana. Prijava je
potrebna samo za arhivu glasnika, sudsku praksu i sl., koje ne koristimo.

| Korak | Zahtev | Odgovor |
|---|---|---|
| stablo oblasti | `REG menu` | JSON stablo: 3 korena (Republički propisi, Prosveta, Međunarodni ugovori), 412 čvorova |
| akti u oblasti | `DI REG/GetRegActs?areaId={id}` | HTML; redovi `sadrzajHier` (1, 1.1 …: podzakonski akti ispod zakona), vrsta, naziv, brojevi glasnika, link `viewAct/{guid}` |
| metapodaci | `REG GetLawActViewByGuid?guid=` | JSON: `id`, `baseTitle`, `areaId`, `links` (brojevi glasnika), `htmlLinks` (osnovni tekst i izmene), `previousVersions`, `attachments`, `versionGuid` |
| ELI | `REG GetEliInfoByGuid?guid=` | `eliLink`, npr. `eli/rep/sgrs/skupstina/zakon/2022/14/1/reg` |
| verzije | `REG GetLawActTimeline?guid=` | lista `{id, versionApplicationDate}` |
| upućivanja | `REG GetGlobalActReferencesByLawActId?lawActId=` | grupe: osnovni tekst i izmene, osnov donošenja, akti doneti na osnovu ovog, … |
| tekst | `REG viewAct/{guid}?lawActId={id}` | HTML prečišćenog teksta; članovi su `<p class="clan">Član N.</p>` |
| lična karta | `REG actIdCard?actId=` | HTML sa ELI i datumima verzije (ne preuzimamo, duplira gornje) |

Po aktu ide 5 zahteva, pa svi zakoni (oko 1.000–1.500 sa zakonima o
potvrđivanju međunarodnih ugovora) traju 7–11 h pri 1 zahtevu na 5 s.
Popis registra je 412 zahteva (oko 40 min).

Test: Ustav iz PIS-a ima 206 članova, kao i pilot sa paragraf.rs.

### Pokretanje

```powershell
# jednom komandom, u pozadini, nezavisno od terminala (Windows zakazani zadatak)
.\alati\izvori\pokreni_u_pozadini.ps1
# napredak
Get-Content ..\SerbianLaw-kes\pis\dnevnik.txt -Tail 20 -Wait
python alati/izvori/pis.py stanje
# zaustavljanje (nastavak kasnije istom komandom)
.\alati\izvori\pokreni_u_pozadini.ps1 -Zaustavi
```

Ručno: `python alati/izvori/pis.py popis`, pa `python alati/izvori/pis.py detalji`
(`--ogranicenje 5` za probu). Keš sirovih odgovora i tekstovi su van repoa, u
`../SerbianLaw-kes` (promenljiva `SERBIANLAW_KES` ili `--kes`).

Izlaz u repou:

- `registar/pis/oblasti.json`: stablo oblasti;
- `registar/pis/popis.jsonl`: svi akti po oblastima (sve vrste, sa hijerarhijom);
- `registar/akti.jsonl`: Ustav, zakoni i zakonici sa metapodacima, ELI,
  verzijama i vezama (model iz plana, odeljak 3.2);
- `registar/pis/greske.jsonl`: akti koji nisu uspeli, ako ih ima.

`detalji` spaja rezultat u `registar/akti.jsonl` po PIS guid-u, pa proba sa
`--ogranicenje` ili kasniji talas (`--vrste`) ne brišu ranije akte. `id` je
slug naziva; kad je zauzet, dodaje se godina osnovnog glasnika, pa broj
glasnika, pa početak guid-a, a jednom dodeljen `id` se ne menja.

Zaštita od blokade (`mreza.py`): u keš ide samo odgovor 200; 403, 429 i 5xx
se ponavljaju uz rastuću pauzu i broje po sajtu, pa posle 6 uzastopnih grešaka
posao staje; staje i posle 10 akata zaredom sa neočekivanim odgovorom.
Opcioni dnevni budžet: `--dnevni-budzet N`. robots.txt se čuva 7 dana.

### Akti samo u PDF-u

Oko 6.100 akata iz registra (među njima oko 1.130 zakona, uglavnom stariji i
ugovori) PIS nudi samo kao PDF: link `viewPdf/{regId}`, bez guid-a i bez
metapodataka. `pis.py pdf` (deo komande `sve`, posle zakona) preuzima
`REG viewPdf?actId={regId}` (`application/pdf`, oko 1–2 MB; ukupno oko
9 GB) u `<keš>/pis/pdf/{regId}.pdf`, jedan zahtev po aktu, prvo zakone.
Spisak sa SHA-256 ide u `registar/pis/pdf.jsonl`, a zakoni i u
`registar/akti.jsonl` sa `pokrivenost: pdf` i ključem `pdf:{regId}`.
Tekst iz PDF-a (OCR gde treba) je poseban korak, potpuno lokalan (bez mreže
i AI servisa):

1. `alati/izvori/pdf_tekst.py --prati` (u pozadini:
   `alati/izvori/pokreni_pdf_tekst.ps1`) izvlači tekst jednom po jedinstvenom
   PDF-u u `<keš>/pis/pdf-tekst/<sha256>.json`, strana po strana. Tekstualni
   sloj ide direktno, uz dekodiranje starih fontova (Službeni list:
   `SLTimesCir` itd., Latin-1 znaci za naša slova; Službeni glasnik RS:
   `CirDutchBeli`, `MyriadCir`… sa 7-bitnim „YU“ kodom `potvr|ivawu`);
   skenirane strane idu na Tesseract (`srp+srp_latn`, tessdata_fast, 300 dpi,
   više strana paralelno, nizak prioritet). Kad se izvlačenje promeni
   (`VERZIJA`), PDF se obrađuje ponovo, ali se OCR strane ne ponavljaju.
   Potrebno: `pip install pymupdf`, Tesseract 5 i traineddata u
   `<keš>/tessdata-fast`.
2. `alati/izvori/pdf_akt.py` iz teksta broja izdvaja konkretan akt: naslov
   iz registra se traži približno (otporno na greške OCR-a), sadržaj broja se
   preskače, akt traje do početka sledećeg akta. Rezultat je
   `<keš>/pis/pdf-akti/<id>/izvorni.txt` (jedan pasus po liniji, ulaz za
   `alati/ingest.py`) i `izvestaj.jsonl` sa ishodom i sigurnošću nalaženja.

## Sledeći korak

1. Parsiranje teksta iz PIS HTML-a u `clanovi.json` (generalizovan ingest,
   plan 5.1), uz poređenje sa pilotom.
2. Podzakonski akti iz `popis.jsonl` (talas 2), istom komandom sa `--vrste`.
3. Prethodne verzije (`previousVersions`) za istorijski talas.

Elektronski glasnik i arhiva su prema opisu PIS-a plaćeni. Koristimo samo
besplatni registar i tekstove važećih propisa; uslove korišćenja
(`/static/termsOfService`) treba pročitati pre talasa 2.
## Podzakonski akti (talas 3)

Pun registar (`pis.py detalji --vrste sve`, 11–12. 12. 2026) ima 14.018 akata sa HTML tekstom, od
toga 12.147 podzakonskih (3.869 odluka, 3.732 pravilnika, 2.099 uredbi, 591 obaveštenje, 370
rešenja …). Pun `akti.jsonl` (~56 MB) ostaje lokalno; u repo ide sažet
`registar/podzakonski.jsonl` (~6 MB: latinica, oblast po id-ju iz `registar/pis/oblasti.json`, bez
istorije veza i izvedenih URL-ova, sa osnovom donošenja iz PIS-a):

```bash
python alati/uvoz_podzakonskih.py registar --iz <pun registar: akti.jsonl iz `pis.py detalji --vrste sve`>
python alati/uvoz_podzakonskih.py redosled            # zakoni po broju podzakonskih akata
python alati/uvoz_podzakonskih.py uvezi --osnov carinski-zakon --osnov zakon-o-javnim-nabavkama
```

Osnov donošenja u PIS-u ima 5.353 podzakonska akta, od toga 5.117 uz zakon koji je već u korpusu.
Akti idu u `propisi/podzakonski/<oblast>/<id>/`; meta.json dobija `donosilac`, `polozaj`
(konstruktor `Polozaj` iz Lean-a) i `osnov_donosenja` (zakon + članovi iz uvoda). `proveri_korpus.py`
proverava *lex superior* (osnov mora biti viši akt) i upozorava kad član osnova ne postoji u
važećem tekstu zakona. Ishod po aktu: `registar/podzakonski-uvoz.json`.

Potpisni blok („Broj …“, „U Beogradu, <datum>“, „Ministar,“) i sve posle njega (prilozi, tabele,
obrasci, šifarnici) `ingest.py` kod podzakonskih akata izdvaja u `clanovi.json → prilozi`, bez
numeracije stavova i bez vektora. Kod zakona se potpis traži samo u poslednjem članu, jer zakon o
potvrđivanju ima potpis ugovora usred teksta. Prikaz priloga na sajtu i u bazi je sledeći korak.

Redosled (predlog): (1) carina i javne nabavke (vertikalni presek, MCP testovi), (2) uredbe i
pravilnici uz kičmene zakone (poreski postupak, PDV, porez na dohodak, ZUP, rad, budžetski sistem),
(3) po zakonima sa najviše uredbi i pravilnika (planiranje i izgradnja, obrazovanje, zaštita
prirode, vazdušni saobraćaj, energetika, elektronske komunikacije, metrologija), (4) opšti akti
NBS i regulatora, (5) ostalo. Pojedinačni akti (rešenja o imenovanju, obaveštenja o stupanju
ugovora na snagu, akti Vlade o osnivanju i sl.) ostaju samo u registru. Akti bez članova
(odluke sa tačkama 1, 2 … ili I, II …) traže strukturu sa tačkom kao osnovnom jedinicom; to je
sledeći korak parsera.
