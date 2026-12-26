Na osnovu člana 62. stav 3. Zakona o elektronskom dokumentu, elektronskoj identifikaciji i uslugama od poverenja u elektronskom poslovanju („Službeni glasnik RSˮ, broj 94/17),

Ministar trgovine, turizma i telekomunikacija donosi

PRAVILNIK

o uslovima za postupke i tehnološka rešenja koji se koriste tokom pouzdanog elektronskog čuvanja dokumenta

"Službeni glasnik RS", br. 94 od 7. decembra 2018, 87 od 19. juna 2020.

###### Član 1 – Uvodna odredba

<a id="cl1-st1"></a>Ovim pravilnikom propisuju se uslovi za postupke i tehnološka rešenja koji se koriste tokom pouzdanog elektronskog čuvanja dokumenta koji u izvornom obliku sadrži kvalifikovani elektronski potpis odnosno pečat i dokumenta kojem je kvalifikovanim elektronskim potpisom odnosno pečatom potvrđena vernost izvornom dokumentu i tačnost dodatno uključenih podataka u skladu sa članom 61. stav 1. tačka 4) Zakona o elektronskom dokumentu, elektronskoj identifikaciji i uslugama od poverenja u elektronskom poslovanju (u daljem tekstu: Zakon).

###### Član 2 – Interna pravila

<a id="cl2-st1"></a>Pouzdano elektronsko čuvanje dokumenta vrši se u skladu sa internim pravilima za pouzdano elektronsko čuvanje dokumenta (u daljem tekstu: interna pravila), na osnovu kojih se postupa tokom pouzdanog elektronskog čuvanja, a kojima se obezbeđuje da pouzdano elektronsko čuvanje ispunjava uslove iz Zakona.

###### Član 3 – Ciljevi pouzdanog čuvanja

<a id="cl3-st1"></a>Kako bi se obezbedila mogućnost dokazivanja validnosti kvalifikovanog elektronskog potpisa odnosno pečata tokom celog perioda čuvanja, pouzdano elektronsko čuvanje dokumenta podrazumeva obezbeđenje:

- 1) dokaza da je dokument postojao u tačno određenom trenutku, zasnovano na kvalifikovanom vremenskom žigu;
- 2) održavanje statusa validnosti kvalifikovanog elektronskog potpisa ili pečata u odnosu na vremenski trenutak iz tačke 1) ovog člana;
- 3) dostupnosti izvorno čuvanog elektronskog dokumenta i svih dodatnih podataka kojima se potvrđuje ispunjenost uslova iz tač. 1) i 2) ovog člana;
- 4) održavanja poverenja u integritet i autentičnost svih podataka iz tačke 3) ovog člana pod pretpostavkom da tokom perioda čuvanja može da se pojavi sumnja u prethodno korišćene kriptografske algoritme, heš funkcije i postupke ili da se dogodi opoziv sertifikata korisnika ili sertifikata pružaoca usluge od poverenja.

###### Član 3a – Primena standarda

<a id="cl3a-st1"></a>Usluga kvalifikovanog elektronskog čuvanja dokumenata obavlja se saglasno zahtevima sledećih standarda:

- 1) ETSI TS 119 511 „Electronic Signatures and Infrastructures (ESI); Policy and security requirements for trust service providers providing long-term preservation of digital signatures or general data using digital signature techniques”;
- 2) ETSI TS 119 512 „Electronic Signatures and Infrastructures (ESI); Protocols for trust service providers providing long-term data preservation services”.

<a id="cl3a-st2"></a>Usluga kvalifikovanog elektronskog čuvanja dokumenta obavlja se i saglasno zahtevima iz drugih standarda na koje se iz standarda iz stava 1. ovog člana direktno i indirektno upućuje, odgovarajućim međunarodnim standardima i preporukama.

###### Član 4 – Kvalifikovani elektronski potpis, odnosno pečat na dokumentu koji se pouzdano elektronski čuva

<a id="cl4-st1"></a>Dokument koji se pouzdano elektronski čuva obavezno mora da ima pridružen kvalifikovani elektronski potpis odnosno pečat, bez obzira da li je u pitanju dokument koji u izvornom obliku sadrži kvalifikovani elektronski potpis, odnosno pečat ili dokument kojem je kvalifikovanim elektronskim potpisom odnosno pečatom iz člana 61. stav 1. tačka 4) Zakona potvrđena vernost izvornom dokumentu i tačnost dodatno uključenih podataka.

<a id="cl4-st2"></a>Format kvalifikovanog elektronskog potpisa odnosno pečata iz stava 1. ovog člana mora da ispunjava jedan od uslova:

- 1) PDF u skladu sa ISO 32000 „Document management Portable document format” i PAdES formatom elektronskog potpisa odnosno pečata u skladu sa ETSI EN 319 142 „Electronic Signatures and Infrastructures (ESI); PAdES digital signatures”;
- 2) ASiC-S kontejner koji u sebi sadrži dokument i elektronski potpis odnosno pečat tog dokumenta u XAdES ili CAdES formatu u skladu sa ETSI EN 319 162 „Electronic Signatures and Infrastructures (ESI); Associated Signature Containers (ASiC)”;
- 3) XAdES format elektronskog potpisa odnosno pečata koji u sebi sadrži potpisan odnosno pečatiran dokument u skladu sa ETSI EN 319 132 „Electronic Signatures and Infrastructures (ESI); XAdES digital signatures”;
- 4) CAdES format elektronskog potpisa odnosno pečata koji u sebi sadrži potpisan odnosno pečatiran dokument u skladu sa ETSI EN 319 122 „Electronic Signatures and Infrastructures (ESI); CAdES digital signatures”.

<a id="cl4-st3"></a>Nivoi XAdES, CAdES i PAdES formata elektronskog potpisa odnosno pečata iz stava 1. ovog člana moraju redom biti XAdES-B-LTA ili XAdES-E-A, CAdES-B-LTA ili CAdES-E-A i PAdES-B-LTA ili PAdES-E-LTV.

###### Član 5 – Nadogradnja kvalifikovanog elektronskog potpisa, odnosno pečata

<a id="cl5-st1"></a>Prilikom otpočinjanja pouzdanog elektronskog čuvanja, vrši se postupak nadogradnje kvalifikovanog elektronskog potpisa, odnosno pečata u XAdES, CAdES ili PAdES formatu na dokumentu koji se čuva, što uključuje:

- 1) ukoliko je kvalifikovani elektronski potpis odnosno pečat na osnovnom XAdES, CAdES odnosno PAdES nivou, kvalifikovanom elektronskom potpisu odnosno pečatu dodaje se kvalifikovani vremenski žig;
- 2) vrši se validacija kvalifikovanog elektronskog potpisa odnosno pečata i tom prilikom se pribavljaju podaci za proveru validnosti kao što su sertifikati i statusi opozvanosti;
- 3) u skladu sa formatom, kvalifikovanom elektronskom potpisu, odnosno pečatu se dodaju nedostajući podaci za proveru validnosti, računa se heš originalno potpisanog odnosno pečatiranog dokumenta zajedno sa samim potpisom odnosno pečatom, kreira se kvalifikovani vremenski žig na osnovu tog heša i u kvalifikovani elektronski potpis odnosno pečat se dodaje i taj vremenski žig.

###### Član 6 – Kvalifikovani elektronski potpis odnosno pečat na dokumentu koji se prima na pouzdano elektronsko čuvanje

<a id="cl6-st1"></a>Dokument koji se prima na pouzdano elektronsko čuvanje mora da ispuni uslove iz člana 4. st. 1. i 2. ovog pravilnika, kao i uslov da je nakon nadogradnje kvalifikovanog elektronskog potpisa odnosno pečata u skladu sa članom 5. ovog pravilnika moguće obezbediti nivoe iz člana 4. stav 3. ovog pravilnika.

###### Član 7 – Ponovna nadogradnja kvalifikovanog elektronskog potpisa odnosno pečata

<a id="cl7-st1"></a>Ponovna nadogradnja kvalifikovanog elektronskog potpisa odnosno pečata na elektronskom dokumentu koji se čuva vrši se obavezno pre nego što:

- 1) istekne sertifikat poslednjeg vremenskog žiga u kvalifikovanom elektronskom potpisu odnosno pečatu;
- 2) iz tehničkih ili formalnih razloga kriptografski algoritam ili heš algoritam koji je upotrebljen u poslednjem vremenskom žigu u kvalifikovanom elektronskom potpisu odnosno pečatu može postati osnov osporavanja validnosti kvalifikovanog elektronskog potpisa odnosno pečata.

<a id="cl7-st2"></a>Ponovna nadogradnja kvalifikovanog elektronskog potpisa odnosno pečata obavlja se po postupku iz člana 5. ovog pravilnika.

###### Član 8 – Informacioni sistem za pouzdano elektronsko čuvanje

<a id="cl8-st1"></a>Pouzdano elektronsko čuvanje dokumenta vrši se u okviru za to namenjenog informacionog sistema (u daljem tekstu: informacioni sistem) kojim upravlja i o kojem se stara rukovalac čuvanja.

<a id="cl8-st2"></a>Informacioni sistemi, zajedno sa odgovarajućim merama određenim internim pravilima, mora da obezbedi da se ponovna nadogradnja kvalifikovanog elektronskog potpisa, odnosno pečata vrši blagovremeno, kako bi se obezbedila mogućnost dokazivanja validnosti kvalifikovanog elektronskog potpisa, odnosno pečata tokom celog perioda čuvanja.

<a id="cl8-st3"></a>Informacioni sistem mora da obezbedi visok nivo zaštite od gubitaka podataka koji se čuvaju, narušavanja integriteta tih podataka i neovlašćenog pristupa tim podacima.

<a id="cl8-st4"></a>Rukovalac čuvanja upravlja informacionim sistemom saglasno standardu ISO/IEC 27001 „Information security management” na način da se smatraju visokorizičnim incidenti koji dovode do gubitaka podataka koji se čuvaju, narušavanja integriteta tih podataka, neovlašćenog pristupa tim podacima ili gubitka mogućnosti dokazivanja validnosti kvalifikovanog elektronskog potpisa odnosno pečata tokom celog perioda čuvanja.

<a id="cl8-st5"></a>Mere zaštite zahtevane standardom iz stava 4. ovog člana dokumentuju se u okviru internih pravila.

###### Član 9

<a id="cl9-st1"></a>U cilju obezbeđivanja tokova pristupa, razmene i obrade podataka, u skladu sa potvrđenim međunarodnim sporazumima, Ministarstvo unutrašnjih poslova može da, pored primene ovog pravilnika, primenjuje i druge uslove koji se odnose na pouzdano elektronsko čuvanje dokumenta, a koji se primenjuju usled specifičnosti informacionih sistema i tehničko-tehnoloških postupaka u Ministarstvu unutrašnjih poslova.

###### Član 10 – Stupanje na snagu

<a id="cl10-st1"></a>Ovaj pravilnik stupa na snagu osmog dana od dana objavljivanja u „Službenom glasniku Republike Srbije”.

## Potpis i prilozi (posle člana 10)

Broj 110-00-53/2018-12

U Beogradu, 21. novembra 2018. godine

Ministar,

dr Rasim Ljajić, s.r.
