# Arhitektura

## Načela

1. **Kanonski korpus je osnova.** Svaki propis se čuva kao strukturisan tekst
   podeljen na član → stav → tačka, sa stabilnim identifikatorima i oznakom
   verzije (broj Službenog glasnika zaključno sa kojim važi prečišćeni tekst).
2. **Lean selektivno.** Formalizuju se samo odredbe koje imaju jasnu logičku ili
   brojčnu strukturu: rokovi, nadležnosti, uslovi, pragovi, postupci
   raspodele. Svaka formalizacija upućuje na tačan član/stav i verziju.
3. **Kolizije u dva koraka.** (1) pretraga korpusa (heuristike, kasnije
   semantička pretraga/LLM) predlaže kandidate; (2) Lean dokazuje saglasnost
   ili daje kontraprimer tamo gde je odredba formalizovana. Pravnu kvalifikaciju
   razlike beleži čovek.
4. **Hijerarhija (parcijalni poredak) i vremensko važenje od početka.** Model
   razlikuje položaj akta (vrsta + teritorijalna nadležnost po Ustavu čl.
   194–195, kao parcijalni poredak, ne linearna skala) i vreme važenja na nivou
   pojedinačne odredbe, i primenjuje pravila *lex superior → lex specialis →
   lex posterior* samo nad normama koje su istovremeno na snazi.

## Struktura repozitorijuma

```
propisi/                       kanonski korpus
  ustav/<akt>/
  zakoni/<oblast>/<akt>/
    meta.json                  identitet, vrsta, Sl. glasnici, verzija, izvor, sha256
    izvorni.txt                prečišćeni tekst iz PIS-a (ćirilica, pasus po liniji)
    clanovi.json               član/stav/tačka/podtačka sa identifikatorima
    istorija.json              raniji tekst izmenjenih članova (samo akti menjani od početka praćenja)
    tekst.md                   čitljiv prikaz sa jedinstvenim sidrima za citiranje
alati/
  ingest.py                    izvorni.txt → clanovi.json + tekst.md (latinica, deterministički)
  izvori/pis_tekst.py          preuzimanje teksta akta iz PIS-a → izvorni.txt + meta.json
  proveri_korpus.py            SHA-256, metapodaci, jedinstveni ID-jevi i HTML sidra
  proveri_reference.py         Lean reference + tekstHash + Akti.lean ↔ korpus
  kandidati_kolizija.py        korak 1 detekcije kolizija → kolizije/kandidati.json
testovi/
  test_ingest.py               zlatni testovi parsera i konverzije PIS HTML-a
kolizije/
  kandidati.json               generisani kandidati (ulaz za pregled i Lean)
lean/                          Lean 4 projekat (bez spoljnih zavisnosti)
  IzveziReference.lean         izvoz svih Lean `Referenca` i `Akti.svi` u JSON (bez regex-a)
  SerbianLaw/Osnove/           Glasnik (+ vrsta glasila, Datum), Akt (parcijalni poredak), Kolizija, Akti
  SerbianLaw/Izbori/           izborno pravo, rokovi, raspodela mandata (D'Hondt + invarijante)
  SerbianLaw/Kolizije/Pilot.lean   registar nalaza: odredbe + status + teorema
docs/
  arhitektura.md               načela, identifikatori i struktura korpusa
  plan-pokrivanja-korpusa.md   otkrivanje i talasi pokrivanja propisa
  skaliranje-mcp-pretrage.md   dizajn skaliranja MCP servera i pretrage na hiljade propisa
```

## Identifikatori

`<akt>/cl-<broj>/st-<n>/t-<m>`, npr. `zinp/cl-60/st-2`, `ustav-rs/cl-101/st-1`.

`<n>` je broj stava kako je odštampan u aktu („(2)“, „(21a)“). Ako akt ne štampa brojeve, `<n>` je redni broj
pasusa koji nije tačka ni podtačka. Kazna u posebnom pasusu („kazniće se …“) pripada stavu iznad sebe; tekst iza tačaka je u
polju `nastavak`. Napomene o brisanim stavovima su u `napomene_redakcije` i ne pomeraju brojeve.
Samostalni članovi zakona o izmenama: `<akt>/izm-<broj>-<godina>/cl-<broj>`,
npr. `zinp/izm-47-2026/cl-17`.

Identifikatori akata u pilotu: `ustav-rs`, `zinp` (Zakon o izboru narodnih
poslanika), `zli` (Zakon o lokalnim izborima), `zipr` (Zakon o izboru
predsednika Republike), `zjbs` (Zakon o jedinstvenom biračkom spisku).
Za trajni javni identifikator predviđa se ELI oznaka iz Pravno-informacionog
sistema (`/eli/rep/sgrs/...`).

## Verzije i praćenje Službenog glasnika

* `meta.json → sluzbeni_glasnik` je istorija objavljivanja (osnovni tekst + izmene),
  a `verzija.zakljucno_sa` oznaka važećeg prečišćenog teksta.
* Nove brojeve prati `alati/prati_glasnik.py`: upisuje novi tekst u `clanovi.json`, a raniji tekst
  izmenjenih članova u `istorija.json` sa intervalima važenja. Opis i ograničenja:
  [pracenje-glasnika.md](pracenje-glasnika.md).
* Svaka Lean `Referenca` može nositi `tekstHash` (SHA-256 prefiks normalizovanog
  teksta stava), pa `proveri_reference.py --lean` (preko `lake exe izvezi-reference`)
  razlikuje stvarnu izmenu citirane odredbe od izmene drugog člana istog zakona.
* Upit „šta je važilo na dan X“ radi za izmene posle broja 120/2026, od kada se glasnik prati.

## Format korpusa

Pilot koristi JSON zbog jednostavnosti obrade. Struktura je projektovana tako
da se 1:1 preslikava u **Akoma Ntoso** (`article`/`paragraph`/`point`, `eId`
`art_60__para_2`), što je planirani izvozni format.

## Izvori

Jedini izvor teksta za korpus je Pravno-informacioni sistem RS
(pravno-informacioni-sistem.rs): redakcijski prečišćen tekst, preuzet
alatom `alati/izvori/pis_tekst.py` i zapisan u `izvorni.txt` na ćirilici, kao
u PIS-u. `tekst.md` i `clanovi.json` su latinična transliteracija. Prečišćeni
tekst je nezvaničan; merodavan je tekst objavljen u Službenom glasniku RS.
Komercijalne baze (npr. paragraf.rs) koriste se samo za ručnu unakrsnu
proveru, nikad kao izvor teksta u repozitorijumu.
