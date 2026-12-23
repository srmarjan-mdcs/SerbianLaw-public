Na osnovu člana 48. stav 4. i člana 49. stav 2. Zakona o elektronskom dokumentu, elektronskoj identifikaciji i uslugama od poverenja u elektronskom poslovanju („Službeni glasnik RS”, broj 94/17),

Ministar trgovine, turizma i telekomunikacija donosi

PRAVILNIK

o validaciji kvalifikovanog elektronskog potpisa i kvalifikovanog elektronskog pečata

"Službeni glasnik RS", broj 43 od 19. juna 2019.

###### Član 1 – Predmet Pravilnika

<a id="cl1-st1"></a>Ovim pravilnikom bliže se propisuju uslovi za postupak validacije kvalifikovanog elektronskog potpisa i kvalifikovanog elektronskog pečata i uslovi za pružanje usluge kvalifikovane validacije kvalifikovanog elektronskog potpisa i kvalifikovanog elektronskog pečata.

###### Član 2 – Značenje pojedinih izraza

<a id="cl2-st1"></a>Pojedini izrazi u smislu ovog pravilnika imaju sledeće značenje:

- 1) usluga kvalifikovane validacije je zajednički naziv za uslugu kvalifikovane validacije kvalifikovanog elektronskog potpisa i uslugu kvalifikovane validacije kvalifikovanog elektronskog pečata;
- 2) aplikacija za validaciju je softverski proizvod u okviru koga je tehnički implementirana validacija kvalifikovanog elektronskog potpisa odnosno pečata;
- 3) upravljačka aplikacija je softverski proizvod koji koristi aplikaciju za validaciju da bi se izvršila validacija kvalifikovanog elektronskog potpisa odnosno pečata;
- 4) status validacije je krajnji rezultat validacije koji proizvodi aplikacija za validaciju i koji vraća upravljačkoj aplikaciji;
- 5) izveštaj validacije je izveštaj o validaciji koji aplikacija za validaciju isporučuje upravljačkoj aplikaciji i putem nje pouzdajućoj strani da bi se omogućio uvid u razloge iz kojih je proizašao odgovarajući status validacije.

###### Član 3 – Aplikacija za validaciju i upravljačka aplikacija

<a id="cl3-st1"></a>Sistem iz člana 48. stav 2. Zakona o elektronskom dokumentu, elektronskoj identifikaciji i uslugama od poverenja u elektronskom poslovanju (u daljem tekstu: Zakon) koji se koristi za validaciju kvalifikovanog elektronskog potpisa odnosno pečata obuhvata aplikaciju za validaciju, u okviru koje je tehnički implementirana validacija, i upravljačku aplikaciju putem koje pouzdajuća strana inicira validaciju i dobija status validacije i izveštaj validacije.

<a id="cl3-st2"></a>Tehnička implementacija validacije iz stava 1. ovog člana mora da bude u skladu sa uslovima iz Zakona.

<a id="cl3-st3"></a>Aplikacija za validaciju i upravljačka aplikacija moraju da budu saglasne zahtevima standarda ETSI EN 319 102-1 „Electronic Signatures and Infrastructures (ESI); Procedures for Creation and Validation of AdES Digital Signatures; Part 1: Creation and Validation” koji se odnosi na validaciju (engleski: „signature validation”) i zahtevima standarda ETSI TS 119 172-4 „Electronic Signatures and Infrastructures (ESI); Signature policies; Part 4: Signature validation policy for European qualified electronic signatures/seals using trusted lists” koji se shodno primenjuju za Javnu listu kvalifikovanih usluga od poverenja.

###### Član 4 – Status validacije

<a id="cl4-st1"></a>Status validacije može imati jednu od tri vrednosti: „uspešno”, „neodređeno” i „neuspešno”.

<a id="cl4-st2"></a>Status validacije „uspešno” znači da su sve kriptografske provere potpisa odnosno pečata, kao i sve druge provere u skladu sa pravilima za validaciju iz člana 3. stav 2. ovog pravilnika uspešne.

<a id="cl4-st3"></a>Status validacije „neodređeno” znači da nisu ispunjeni svi uslovi za status validacije „uspešno”, s tim da postoji mogućnost da se steknu uslovi za status validacije „uspešno” na osnovu dodatnih činjenica koje su se u postupku validacije smatrale nepoznatim.

<a id="cl4-st4"></a>Status validacije „neuspešno” znači da nisu ispunjeni uslovi ni za status validacije „uspešno” ni za status validacije „neodređeno”.

<a id="cl4-st5"></a>Aplikacija za validaciju može omogućiti da preko upravljačke aplikacije budu navedeni dodatni uslovi kojima se preciziraju činjenice od značaja za validaciju u slučajevima kada bi bez tih činjenica status validacije bio „neodređeno”.

<a id="cl4-st6"></a>Prilikom primene standarda na koje se upućuje iz ovog pravilnika, za statuse validacije „uspešno”, „neodređeno” i „neuspešno” se primenjuju zahtevi koji se odnose na statuse koji su u standardima označeni sa „TOTAL-PASSED”, „INDETERMINATE” i „TOTAL-FAILED”, tim redom.

###### Član 5 – Primena standarda ETSI TS 119 441

<a id="cl5-st1"></a>Usluga kvalifikovane validacije obavlja se saglasno zahtevima standarda ETSI TS 119 441 „Electronic Signatures and Infrastructures (ESI); Policy requirements for TSP providing signature validation services” (u daljem tekstu: ETSI TS 119 441) koji se odnose na uslugu kvalifikovane validacije, uključujući zahteve iz drugih standarda na koje se iz tog standarda direktno i indirektno upućuje, odgovarajućim međunarodnim standardima i preporukama, odnosno drugim standardima, dokumentima i preporukama koje se odnose na pružanje usluge kvalifikovane validacije utvrđenim ovim pravilnikom.

###### Član 6 – Politika usluge kvalifikovane validacije i praktična pravila usluge kvalifikovane validacije

<a id="cl6-st1"></a>Politika usluge kvalifikovane validacije (u daljem tekstu: politika usluge validacije) definiše zahteve koje treba da ispunjava usluga kvalifikovane validacije, dok praktična pravila za pružanje usluge kvalifikovane validacije (u daljem tekstu: praktična pravila usluge validacije) definišu operativne procedure u cilju ispunjenja tih zahteva, tj. način na koji pružalac usluge kvalifikovane validacije ispunjava tehničke, organizacione i proceduralne zahteve poslovanja koji su određeni u politici validacije.

<a id="cl6-st2"></a>Politika usluge validacije definiše se nezavisno od specifičnog operativnog okruženja pružaoca usluge kvalifikovane validacije, dok praktična pravila usluge validacije daju detaljan opis organizacione strukture, operativnih procedura, kao i fizičko i računarsko okruženje pružaoca usluge kvalifikovane validacije.

###### Član 7 – Uslovi koje treba da ispunjavaju politika usluge validacije i praktična pravila usluge validacije

<a id="cl7-st1"></a>Politika usluge validacije i praktična pravila usluge validacije moraju biti usklađeni sa odredbama Zakona, odredbama propisa donetih na osnovu Zakona, kao i zahtevima standarda koji su tim propisima propisani da se primenjuju.

<a id="cl7-st2"></a>Politika usluge validacije treba da ispunjava zahteve iz standarda ETSI TS 119 441, uključujući zahteve iz drugih standarda na koje se iz tog standarda direktno i indirektno upućuje, a koji se odnose na politiku usluge validacije (engl. „signature validation service policy”).

<a id="cl7-st3"></a>Praktična pravila usluge validacije treba da ispunjavaju zahteve iz standarda ETSI TS 119 441, uključujući zahteve iz drugih standarda na koje se iz tog standarda direktno i indirektno upućuje, a koji se odnose na praktična pravila usluge validacije (engl. „signature validation service practice statement”).

###### Član 8 – Podržani formati elektronskog potpisa odnosno pečata

<a id="cl8-st1"></a>Usluga kvalifikovane validacije obavezno podržava formate elektronskog potpisa odnosno pečata koji ispunjavaju uslove iz člana 4. stav 2. Pravilnika o uslovima za postupke i tehnološka rešenja koji se koriste tokom pouzdanog elektronskog čuvanja dokumenata („Službeni glasnik RS”, broj 94/18).

###### Član 9 – Tehnički protokol komunikacije

<a id="cl9-st1"></a>Usluga kvalifikovane validacije treba da omogući korišćenje usluge putem protokola za validaciju saglasno standardu ETSI TS 119 442 „Electronic Signatures and Infrastructures (ESI); Protocol profiles for trust service providers providing AdES digital signature validation services”.

###### Član 10 – Korisnički interfejs

<a id="cl10-st1"></a>Pored korišćenja usluge na način iz člana 9. ovog pravilnika, usluga kvalifikovane validacije može da obuhvati i korisnički interfejs putem koga se može koristiti usluga i u tom slučaju korisnički interfejs, pored prikaza statusa validacije, treba da:

- 1) predstavi rezultat kriptografske provere potpisa odnosno pečata (u daljem tekstu: verifikacija) na način koji je jasan korisniku;
- 2) omogući, na zahtev korisnika, sažet prikaz rezultata validacije u formi razumljivoj za korisnika;
- 3) omogući prikaz izveštaja validacije;
- 4) u slučaju validacije elektronskog potpisa omogući prikaz identiteta potpisnika, uključujući:
  - (1) ime i prezime ili pseudonim potpisnika , pri čemu u slučaju navođenja pseudonima mora biti jasno naznačeno da je u pitanju pseudonim,
  - (2) JMBG, odnosno evidencijski broj za stranca, ukoliko je sadržan u sertifikatu,
  - (3) brojeve putnih isprava, ukoliko su sadržani u sertifikatu,
  - (4) ostale atribute polja „Subject” iz sertifikata koji nisu obuhvaćeni podacima iz podtačke od (1) do (3) ove tačke, ukoliko postoje,
  - (5) potpisane atribute (engl. „signed attributes”), ukoliko postoje,
  - (6) naziv pružaoca usluge izdavanja kvalifikovanog elektronskog sertifikata koji je izdao sertifikat;
- 5) u slučaju validacije elektronskog pečata omogući prikaz identiteta pečatioca, uključujući:
  - (1) naziv odnosno puno poslovno ime pečatioca,
  - (2) matični broj pečatioca, ukoliko je sadržan u sertifikatu,
  - (3) poreski identifikacioni broj pečatioca, ukoliko je sadržan u sertifikatu,
  - (4) ostale atribute polja „Subject” iz sertifikata koji nisu obuhvaćeni podacima iz podtačke od (1) do (3) ove tačke, ukoliko postoje,
  - (5) potpisane atribute (engl. „signed attributes”), ukoliko postoje,
  - (6) naziv pružaoca usluge izdavanja kvalifikovanog elektronskog sertifikata koji je izdao sertifikat;
- 6) prikaže napomenu da je verifikacija izvršena po pravilima za verifikaciju kvalifikovanog elektronskog potpisa odnosno pečata u skladu sa propisima Republike Srbije;
- 7) prikaže napomenu o dodatnim uslovima kojima se preciziraju činjenice od značaja za validaciju iz člana 4. stav 5. ovog pravilnika, ukoliko takvi dodatni uslovi postoje;
- 8) bude saglasna sa odredbama standarda ETSI TS 119 101 „Electronic Signatures and Infrastructures (ESI); Policy and security requirements for applications for signature creation and signature validation” koje se odnose korisnički interfejs (engl. „user interface”).

###### Član 11

<a id="cl11-st1"></a>Ovaj pravilnik stupa na snagu osmog dana od dana objavljivanja u „Službenom glasniku Republike Srbije”.

## Potpis i prilozi (posle člana 11)

Broj 110-00-39/2019-12

U Beogradu, 1. juna 2019. godine

Ministar,

dr Rasim Ljajić, s.r.
