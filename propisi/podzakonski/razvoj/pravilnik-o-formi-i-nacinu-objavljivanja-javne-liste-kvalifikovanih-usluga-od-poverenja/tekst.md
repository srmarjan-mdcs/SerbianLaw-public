Na osnovu člana 38. stav 4. Zakona o elektronskom dokumentu, elektronskoj identifikaciji i uslugama od poverenja u elektronskom poslovanju („Službeni glasnik RSˮ, broj 94/17),

Ministar trgovine, turizma i telekomunikacija donosi

PRAVILNIK

o formi i načinu objavljivanja Javne liste kvalifikovanih usluga od poverenja

"Službeni glasnik RS", br. 4 od 25. januara 2019, 79 od 28. avgusta 2026.

###### Član 1

<a id="cl1-st1"></a>Ovim pravilnikom propisuje se forma i način objavljivanja Javne liste kvalifikovanih usluga od poverenja.

###### Član 2

<a id="cl2-st1"></a>Javna lista kvalifikovanih usluga od poverenja pouzdajućim stranama obezbeđuje pouzdanu informaciju o statusu pružaoca kvalifikovanih usluga od poverenja i njihovih kvalifikovanih usluga, na osnovu podataka upisanim u Registar pružalaca kvalifikovanih usluga od poverenja (u daljem tekstu: Registar), u skladu sa Zakonom o elektronskom dokumentu, elektronskoj identifikaciji i uslugama od poverenja u elektronskom poslovanju (u daljem tekstu: Zakon).

<a id="cl2-st2"></a>Javna lista kvalifikovanih usluga od poverenja sadrži informaciju o relevantnim proteklim događajima u vezi sa statusom sadašnjih i bivših pružalaca i njihovih usluga tokom vremena, uključujući informaciju o početku pružanja, gubitku celovitosti usluge od poverenja, privremenoj zabrani, prestanku pružanja usluge, brisanju iz Registra i drugim događajima zabeleženim u okviru poslova vođenja Registra, inspekcijskog nadzora ili događajima prijavljenim od strane pružaoca, a koji utiču na prihvatljivost kvalifikovane usluge od poverenja i postupak utvrđivanja njenog statusa u određenom vremenskom trenutku.

###### Član 3

<a id="cl3-st1"></a>Pouzdajuća strana koristi Javnu listu kvalifikovanih usluga od poverenja u postupku utvrđivanja kvalifikovanog statusa pružaoca, pružene kvalifikovane usluge od poverenja i kvalifikovanog statusa drugih elemenata proisteklih iz pružene usluge, poput utvrđivanja kvalifikovanog statusa izdatog sertifikata za elektronski potpis, pečat ili autentikaciju veb sajtova, u odnosu na sadašnji ili određeni vremenski trenutak u prošlosti nakon što je usluga pružena.

###### Član 4

<a id="cl4-st1"></a>Ministarstvo nadležno za elektronsko poslovanje postupa kao operator Javne liste kvalifikovanih usluga od poverenja (engleski: „Trusted List Scheme Operator – TLSOˮ, u daljem tekstu: Operator) u skladu sa Zakonom i standardom ETSI TS 119 612 „Electronic Signatures and Infrastructures (ESI); Trusted Listsˮ, verzija 2.4.1, uvažavajući u skladu sa važećim propisima Republike Srbije član 22. stav 3. Uredbe (EU) br. 910/2014 Evropskog parlamenta i Saveta od 23. jula 2014. godine o elektronskoj identifikaciji i uslugama od poverenja za elektronske transakcije na unutrašnjem tržištu i stavljanju van snage Direktive 1999/93/EZ, sa izmenama iz Uredbe (EU) 2024/1183 Evropskog parlamenta i Saveta od 11. aprila 2024. godine (u daljem tekstu: Uredba eIDAS).

###### Član 5

<a id="cl5-st1"></a>Operator formira i objavljuje Javnu listu kvalifikovanih usluga od poverenja u skladu sa standardom ETSI TS 119 612 u formi pogodnoj za automatsku obradu kao elektronski dokument u XML formatu potpisan naprednim elektronskim pečatom.

<a id="cl5-st2"></a>Operator dodatno formira i objavljuje prateći dokument koji sadrži SHA-256 otisak potpisane liste iz stava 1. ovog člana.

<a id="cl5-st3"></a>Dokumenti iz st. 1. i 2. ovog člana objavljuju se na namenskom veb sajtu Javne liste kvalifikovanih usluga od poverenja.

<a id="cl5-st4"></a>Operator osim poslednjeg objavljenog izdanja može da učini dostupnim i arhivu prethodnih izdanja dokumenata iz st. 1. i 2. ovog člana.

###### Član 6

<a id="cl6-st1"></a>Operator je dužan da obezbedi visok nivo dostupnosti i ažurnosti objavljene Javne liste kvalifikovanih usluga od poverenja kao i kompatibilnost objavljene liste sa aktuelnim tehničkim standardima.

###### Član 7

<a id="cl7-st1"></a>Veb sajt Javne liste kvalifikovanih usluga od poverenja mora da bude registrovana na domenu gov.rs, na nepromenjivoj adresi, kako bi se obezbedila dugoročna dostupnost veb sajta.

<a id="cl7-st2"></a>Ažurna verzija dokumenta iz člana 5. stav 1. ovog pravilnika može se preuzeti preko veb sajta Javne liste kvalifikovanih usluga od poverenja u skladu sa standardom ETSI TS 119 612, odeljak „6.1 TL publicationˮ. Veb adresa dokumenta u XML formatu obavezno se završava sa „.xmlˮ. Prateći dokument iz člana 5. stav 2. ovog pravilnika objavljuje se na veb adresi kod koje je krajnji nastavak „.xmlˮ zamenjen nastavkom „.sha2ˮ.

<a id="cl7-st3"></a>Veb sajt obavezno isporučuje dokument sa HTTP zaglavljem „Content-Type: application/vnd.etsi.tsl+xmlˮ.

###### Član 8

<a id="cl8-st1"></a>Javna lista kvalifikovanih usluga od poverenja može da bude dodatno predstavljena i u formi pogodnoj za prikaz pouzdajućoj strani pod uslovom da je u dokumentu u toj formi naglašeno da informacije sadržane u dokumentu odgovaraju informacijama u dokumentu iz člana 5. ovog pravilnika, kao i da pored toga jedino dokument u formi iz člana 5. ovog pravilnika predstavlja referentni izvor informacija o kvalifikovanom statusu pružaoca i njihovih usluga.

###### Član 9

<a id="cl9-st1"></a>Javna lista kvalifikovanih usluga od poverenja sadrži sledeće vrednosti polja prema standardu ETSI TS 119 612:

- 1) Polje „TSLTypeˮ odeljak 5.3.3 ima vrednost „http://uri.etsi.org/TrstSvc/TrustedList/TSLType/RSlistˮ.
- 2) Polje „StatusDeterminationApproachˮ odeljak 5.3.8 ima vrednost „http://uri.etsi.org/TrstSvc/TrustedList/StatusDetn/RSdeterminationˮ.
- 3) Polje „SchemeTerritoryˮ odeljak 5.3.10 ima vrednost „RSˮ.

###### Član 10

<a id="cl10-st1"></a>Prema standardu ETSI TS 119 612 podaci u Javnoj listi kvalifikovanih usluga od poverenja unose se na engleskom jeziku sa kodnom oznakom „enˮ u UTF-8 kodiranju.

<a id="cl10-st2"></a>Polja koja podržavaju unos na više jezika unose se najmanje na srpskom i engleskom jeziku. Oznaka jezika zadaje se prema dokumentu IETF RFC 5646. Podaci na srpskom jeziku unose se ćirilicom sa oznakom „sr-cyrlˮ u UTF-8 kodiranju.

<a id="cl10-st3"></a>Veze ka drugim stranicama označavaju se odgovarajućom oznakom prema jeziku i pismu ciljne stranice.

<a id="cl10-st4"></a>Identifikacioni i adresni podaci pružalaca kvalifikovanih usluga od poverenja prenose se direktno iz odgovarajućeg registra u izvornom jeziku i pismu sa odgovarajućom oznakom („sr-cyrlˮ, „sr-latnˮ ili drugo).

<a id="cl10-st5"></a>Ukoliko identifikacioni i adresni podaci nisu uneti na barem jednom jeziku na latiničnom pismu (prema definiciji ISO 10646), u skladu sa standardom ETSI TS 119 612 aneks E. Pored izvornog unosa u višejezičnom polju dodaje se i unos transkripcijom na najmanje jednom jeziku latiničnim pismom sa odgovarajućom oznakom („sr-latnˮ, „enˮ ili drugo).

###### Član 11

<a id="cl11-st1"></a>Polje TSL name prema standardu ETSI TS 119 612 odeljak 5.3.6 ima višejezičnu vrednost:

- 1) Za jezičku oznaku „sr-cyrlˮ vrednost „RS: Javna lista kvalifikovanih usluga poverenja prema Zakonu o elektronskom dokumentu, elektronskoj identifikaciji i uslugama od poverenja u elektronskom poslovanjuˮ;
- 2) Za jezičku oznaku „enˮ vrednost „RS: Public qualified service status list in accordance to Law on Electronic Document, Electronic Identification and Trust Services in electronic businessˮ.

###### Član 12

<a id="cl12-st1"></a>Operator je dužan da obezbedi stranicu sa dodatnim informacijama o Javnoj listi kvalifikovanih usluga od poverenja, na srpskom i engleskom jeziku, koja pouzdajućoj strani pruža pregled zakonskog okvira za kvalifikovane usluge od poverenja, a posebno:

- 1) identifikaciju i kontakt podatke Ministarstva kao:
  - (1) operatora Javne liste kvalifikovanih usluga od poverenja prema ovom pravilniku;
  - (2) tela koje vrši inspekcijski nadzor nad primenom Zakona, odnosno nad pružaocima kvalifikovanih usluga od poverenja;
- 2) kriterijume za sticanje kvalifikovanog statusa pružaoca usluge od poverenja u skladu sa Zakonom i obaveze koje pružaoci usluga od poverenja i kvalifikovane usluge od poverenja moraju da ispune kako bi zadržali status kvalifikovanog pružaoca usluge od poverenja i kvalifikovane usluge od poverenja;
- 3) uslove pod kojima može doći do privremene zabrane ili opoziva kvalifikovanog statusa pružaoca usluge od poverenja i kvalifikovane usluge od poverenja.

<a id="cl12-st2"></a>Javna lista kvalifikovanih usluga od poverenja sadrži veze ka stranicama na srpskom i engleskom jeziku iz stava 1. ovog člana prema ETSI TS 119 612 u polju „SchemeInformationURIˮ (odeljak 5.3.7), polju „SchemeTypeCommunityRulesˮ (odeljak 5.3.8) i polju „PolicyOrLegalNoticeˮ (odeljak 5.3.11).

###### Član 13

<a id="cl13-st1"></a>Operator obezbeđuje informacionu podršku u vidu aplikacije, aplikativnog rešenja odnosno informacionog sistema za formiranje, potpisivanje i objavljivanje Javne liste kvalifikovanih usluga od poverenja.

###### Član 14

<a id="cl14-st1"></a>Pri formiranju, potpisivanju i objavljivanju Javne liste kvalifikovanih usluga od poverenja operator treba da obezbedi sledeće:

- 1) XML dokument i otisak iz člana 5. ovog pravilnika treba da budu izrađeni i ažurirani korišćenjem alata iz člana 13. ovog pravilnika;
- 2) sredstvo za potpisivanje odnosno pečatiranje Javne liste kvalifikovanih usluga od poverenja treba da garantuje pouzdanost i integritet prilikom upravljanja tim sredstvom, odnosnom prilikom postupka kreiranja, oglašavanja, čuvanja, aktiviranja sredstva i stavljanja sredstva van upotrebe;
- 3) primenu mera radi sprečavanja neovlašćenog korišćenja sredstva za potpisivanje odnosno pečatiranje kao i neovlašćeno objavljivanje na veb sajtu na kome je objavljena Javna lista kvalifikovanih usluga od poverenja;
- 4) pravovremeno reagovanje u slučaju incidenata uključujući kompromitaciju sredstva za potpisivanje odnosno pečatiranje Javne liste kvalifikovanih usluga od poverenja, kompromitaciju ili nedostupnost veb sajta na kojoj je objavljena Javna lista kvalifikovanih usluga od poverenja ili nedostupnost tehničkog rešenja za izradu dokumenata iz člana 13. ovog pravilnika;
- 5) ažurne, tačne, potpune i autentične podatke u objavljenoj Javnoj listi kvalifikovanih usluga od poverenja.

###### Član 15

<a id="cl15-st1"></a>Operator obezbeđuje da u svakom trenutku postoje najmanje dva nezavisna seta podataka za formiranje potpisa kojima se može obaviti potpisivanje Javne liste kvalifikovanih usluga od poverenja, pri čemu je razlika u njihovom važenju najmanje tri meseca.

<a id="cl15-st2"></a>Podaci o sertifikatu kojim je podržan potpis Javne liste kvalifikovanih usluga od poverenja, uključujući SHA-256 otisak objavljuju se u „Službenom glasniku Republike Srbijeˮ.

<a id="cl15-st3"></a>Svi dostupni sertifikati za potpisivanje sledećeg izdanja objavljene liste se ugrađuju u objavljenu listu u polju „PointersToOtherTSLˮ pod putanjom „OtherTSLPointer / ServiceDigitalIdentities / ServiceDigitalIdentity / DigitalIdˮ uključujući sertifikat povezan sa podacima za proveru potpisa ili pečata koji će biti iskorišćen za potpisivanje trenutnog izdanja liste.

###### Član 16

<a id="cl16-st1"></a>Integritet i autentičnost javne liste kvalifikovanih usluga od poverenja u formatu iz člana 5. ovog pravilnika osigurava se naprednim elektronskim pečatom u skladu sa zahtevima standarda ETSI TS 119 612, a naročito zahtevima utvrđenim u prilogu B tog standarda, uvažavajući u skladu sa važećim propisima Republike Srbije Odluku Evropske Komisije (EU) broj 2025/2164.

<a id="cl16-st2"></a>Sredstvo za formiranje pečata mora da ispunjava uslove za kvalifikovana sredstva za kreiranje elektronskog pečata u skladu sa Zakonom.

<a id="cl16-st3"></a>Operator može da koristi sredstvo i elektronski sertifikat povezan sa podacima za proveru pečata izdat unutar interne PKI infrastrukture operatora, samopotpisani sertifikat ili sertifikat izdat od strane pružaoca kvalifikovane usluge od poverenja čija se usluga nalazi uključena u formiranu listu, na način kako je predviđeno internim pravilima iz člana 13. ovog pravilnika.

<a id="cl16-st4"></a>Ukoliko operator koristi sertifikat izdat od strane pružaoca kvalifikovane usluge od poverenja, kvalifikovani status pružaoca usluge od poverenja i izdatog sertifikata nije relevantan za utvrđivanje validnosti potpisa Javne liste kvalifikovanih usluga od poverenja.

<a id="cl16-st5"></a>Elektronski pečat XML dokumenta iz stava 1. ovog člana može da sadrži samo jedan sertifikat povezan sa podacima za proveru pečata.

###### Član 17

<a id="cl17-st1"></a>Elektronski sertifikat iz člana 15. ovog pravilnika obavezno ima sledeće vrednosti u skladu sa standardom ETSI TS 119 612:

- 1) U polju „Subjectˮ, vrednost „Country codeˮ je „RSˮ, a „Organizationˮ odgovara identifikaciji Operatora;
- 2) Polje „KeyUsageˮ ima vrednost „nonRepudiationˮ (contentCommitment);
- 3) Polje „ExtendedKeyUsageˮ ima vrednost „id-tsl-kp-tslSigningˮ (0.4.0.2231.3.0);
- 4) Polje „BasicConstraintsˮ ima vrednost „CA=falseˮ;
- 5) Polje „SubjectKeyIdentifier” mora biti prisutno u skladu sa napomenom u standardu.

<a id="cl17-st2"></a>Elektronski sertifikat iz člana 15. ovog pravilnika se uvek izdaje u odnosu na nove podatke za proveru i formiranje elektronskog potpisa odnosno pečata. Dozvoljeno vreme upotrebe ključa odgovara validnosti elektronskog sertifikata.

###### Član 18

<a id="cl18-st1"></a>Operator formira i objavljuje Javnu listu kvalifikovanih usluga od poverenja najmanje jednom u šest meseci i pri svakoj promeni statusa pružalaca kvalifikovanih usluga od poverenja i kvalifikovanih usluga od poverenja.

<a id="cl18-st2"></a>Operator obezbeđuje proceduru obaveštavanja između operatora i pružalaca kvalifikovanih usluga od poverenja, kao i inspekcije za elektronsku identifikaciju i usluge od poverenja u elektronskom poslovanju tako da pri svakoj promeni podataka objavljenih u Javnoj listi kvalifikovanih usluga od poverenja novo izdanje liste bude objavljeno najkasnije u roku od 24 časa od nastale promene.

<a id="cl18-st3"></a>Izuzetno od stava 2. ovog člana, operator obezbeđuje da pri svakoj promeni u kvalifikovanom statusu pružaoca ili usluge od poverenja novo izdanje liste bude objavljeno najkasnije u roku od četiri časa od nastale promene.

###### Član 19

<a id="cl19-st1"></a>Javna lista kvalifikovanih usluga od poverenja trajno zadržava sve zapise o statusu pružalaca kvalifikovanih usluga od poverenja i kvalifikovanih usluga od poverenja koji su uneti od početka vođenja Javne liste kvalifikovanih usluga od poverenja.

<a id="cl19-st2"></a>U slučaju brisanja kvalifikovane usluge od poverenja iz registra, status usluge se menja u „withdrawn”.

###### Član 20

<a id="cl20-st1"></a>Ovaj pravilnik stupa na snagu osmog dana od dana objavljivanja u „Službenom glasniku Republike Srbije”.

## Potpis i prilozi (posle člana 20)

Broj 110-00-66/2018-12

U Beogradu, 14. januara 2019. godine

Ministar,

dr Rasim Ljajić, s.r.
