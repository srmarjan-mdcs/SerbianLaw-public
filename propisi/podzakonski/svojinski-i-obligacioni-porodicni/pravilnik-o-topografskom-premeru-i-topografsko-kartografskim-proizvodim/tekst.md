Na osnovu člana 181. tač. 13) i 17) Zakona o državnom premeru i katastru („Službeni glasnik RS”, br. 72/09, 18/10 i 65/13),

Direktor Republičkog geodetskog zavoda donosi

PRAVILNIK

o topografskom premeru i topografsko-kartografskim proizvodima

"Službeni glasnik RS", broj 7 od 23. januara 2015.

### I. UVODNE ODREDBE

###### Član 1

<a id="cl1-st1"></a>Ovim pravilnikom propisuju se tehnički normativi, metode i način rada kod topografskog premera, sadržaj topografsko-kartografskih proizvoda, sadržaj tehničke dokumentacije za realizaciju topografskog premera i izradu topografsko-kartografskih proizvoda, kontrola kvaliteta kod topografskog premera i izrade topografsko-kartografskih proizvoda, arhiviranje i distribucija topografsko-kartografskih proizvoda.

###### Član 2

<a id="cl2-st1"></a>Pojedini izrazi i skraćenice upotrebljeni u ovom pravilniku imaju sledeće značenje:

- 1) „apsolutna visinska tačnost digitalnog visinskog modela” jeste mera tačnosti visina tačaka koje definišu digitalni visinski model u odnosu na referentnu visinsku površ;
- 2) „boresight kalibracija” jeste metod kojim se definiše odstupanje između centra IMU jedinice i projekcionog centra kamere;
- 3) „vinjetiranje” jeste pad osvetljenosti od sredine ka ivici snimka;
- 4) „geodetsko-katastarski informacioni sistem” predstavlja informacioni sistem koji se sastoji od podataka i servisa osnovnih geodetskih radova, katastra nepokretnosti, adresnog registra, registra prostornih jedinica, registra geografskih imena, katastra vodova i topografsko-kartografskih podataka, kao i drugih podataka u skladu sa Zakonom o državnom premeru i katastru;
- 5) „geografska imena” jesu imena naseljenih mesta i fizičko-geografskih objekata (planina, reka, jezera, i dr.);
- 6) „georeferenciranje” jeste postupak kojim se obezbeđuje jednoznačno pozicioniranje podataka u geografskom prostoru;
- 7) „GDOP” (Geometric Dilution of Precision) predstavlja meru kvaliteta geometrije globalnog pozicionog sistema, tj. meru uticaja geometrije satelita na preciznost globalnog pozicionog sistema i izražava se kroz horizontalne (HDOP – Horizontal Dilution of Precision), vertikalne (VDOP – Vertical Dilution of Precision), prostorne (PDOP – Positional Dilution of Precision) i vremenske (TDOP – Time Dilution of Precision) faktore preciznosti;
- 8) „GNSS” (Global Navigation Satellite System) – globalni navigacioni satelitski sistem;
- 9) „GPS” (Global Positioning System) – globalni pozicioni sistem;
- 10) „daljinska detekcija” jeste metod prikupljanja informacija putem sistema koji nisu u direktnom fizičkom kontaktu sa ispitivanom pojavom ili objektom;
- 11) „digitalni broj – DN” (eng. digital number) jeste diskretna vrednost piksela kojom se definiše njegov spektralni intenzitet i izražava se vrednošću od 0 do 255;
- 12) „digitalni visinski model – DVM” jeste matematički definisana kontinualna površ u digitalnom obliku koja u dovoljnoj meri predstavlja visinsku strukturu površi od interesa;
- 13) „digitalni model terena – DMT” jeste matematički definisana kontinualna površ u digitalnom obliku koja u dovoljnoj meri predstavlja teren;
- 14) „digitalni model površi – DMP” jeste matematički definisana kontinualna površ u digitalnom obliku koja u dovoljnoj meri predstavlja teren i prirodne i veštačke objekte koji se nalaze na terenu;
- 15) „digitalni ortofoto – DOF” jeste georeferencirana digitalna slika dela površi zemlje određenih dimenzija koja ima karakteristike ortogonalne projekcije, dobijena postupkom ortorektifikacije digitalnih aerofotogrametrijskih snimaka, digitalnih satelitskih snimaka ili snimaka dobijenih ostalim metodama daljinske detekcije;
- 16) „digitalna slika” jeste slika koja je definisana u binarnoj formi i sastoji se od matrice piksela, gde se svaki piksel slike sastoji od jednog ili više bitova informacija kojima se definišu njegove digitalne karakteristike (veličina, boja i osvetljenost – spektralni intenzitet);
- 17) „digitalni snimak” jeste snimak u digitalnom rasterskom obliku dobijen u postupku aerofotogrametrijskog snimanja, satelitskog snimanja ili ostalim metodama daljinske detekcije;
- 18) „format rasterskog fajla” jeste način zapisa digitalne slike;
- 19) „INS” (Inertial Navigation System) jeste inercijalni navigacioni sistem koji koristi računar, senzore pomeraja (akcelerometre) i senzore prostorne rotacije (žiroskope) za kontinualno računanje pozicije, orijentacije i brzine (pravac i brzinu kretanja) letelice bez korišćenja eksternih referenci;
- 20) „IMU” (Inertial Measurement Unit) jeste elektronski uređaj koji detektuje promene u prostornoj rotaciji letelice;
- 21) „kartografski simbol” jeste pojednostavljeni pisani ili grafički znak kojim se na kartama prikazuje neki objekat, pojava ili njihov stvarni međusobni odnos;
- 22) „lever arm kalibracija” jeste metod kojim se određuje odstupanje između GPS jedinice i projekcionog centra kamere;
- 23) „LiDAR” (Light Detection and Ranging) jeste metod koji se zasniva na korišćenju laserske svetlosti za određivanje rastojanja od senzora do objekata u prostoru;
- 24) „metapodaci” jesu skup podataka koji opisuju, objašnjavaju, lociraju ili na drugi način čine lakšim pretraživanje, korišćenje ili upravljanje nekim izvorom informacija;
- 25) „mrtvi uglovi” jesu područja na snimku na kojima nije moguće videti detalj referentne površi usled preslikavanja visokih objekata kod centralne projekcije;
- 26) „NIGP – nacionalna infrastruktura geoprostornih podataka” predstavlja strategiju, tehnologiju, pravila, standarde i ljudske resurse koji su potrebni za prikupljanje, obradu, čuvanje, pristup, razmenu i optimalno korišćenje geoprostornih podataka Republike Srbije;
- 27) „ortofoto mozaik” jeste slika nastala spajanjem dva ili više međusobno preklapajućih ili graničnih ortorektifikovanih snimaka, gde su ivice njihovih spojeva sadržajno i radiometrijski uklopljene tako da čine kontinualnu sliku;
- 28) „ortorektifikacija” jeste postupak diferencijalne rektifikacije kojim se perspektivna projekcija prevodi u ortogonalnu, otklanjaju efekti nagiba ose snimanja kamere i uticaj reljefa terena na sadržaj snimka;
- 29) „ortorektifikovani snimak” jeste snimak kod koga je primenjen postupak ortorektifikacije;
- 30) „osnovni topografski model” predstavlja apstrakciju prostora Republike Srbije i čine ga definisani topografski objekti sa pripadajućim opisom svojstava i međusobnih odnosa (atributi i relacije), obuhvatom prikupljanja, pravilima kreiranja i načinom prikaza, a izrađuje se na osnovama i principima geografskog informacionog sistema;
- 31) „piksel” jeste najmanji diskretni element digitalne slike za koji se vodi digitalna karakteristika;
- 32) „prostorna rezolucija DOF-a” jeste dimenzija piksela DOF-a na terenu – GSD (Ground Sample Distance);
- 33) „radiometrijska korekcija” jeste korekcija digitalnog broja (DN);
- 34) „radijalno pomeranje slike objekta” (Δr) jeste odstupanje stvarne gornje površi objekta od njegove ortogonalne projekcije na referentnu površ i računa se po formuli:

<a id="cl2-st2"></a>gde su:

<a id="cl2-st3"></a>r – radijalno odstupanje tačke od nadira slike

<a id="cl2-st4"></a>ccam – konstanta kamere

<a id="cl2-st5"></a>ms – imenilac razmere snimanja

<a id="cl2-st6"></a>ΔZ – rastojanje izabranih tačaka gornje površi objekta od referentne ravni;

- 35) „radijalna poziciona greška na DOF-u” (ΔR0) jeste položajno odstupanje tačke od njene ortogonalne projekcije na referentnu površ i računa se po formuli:

<a id="cl2-st7"></a>gde je Δh – odstupanje visine izabrane tačke od njene visine na referentnoj površi;

- 36) „r” jeste radijalno odstupanje tačke od nadira slike i računa se po formuli:

<a id="cl2-st8"></a>gde su:

<a id="cl2-st9"></a>p – veličina podužnog preklopa snimaka izražena u decimalnom zapisu

<a id="cl2-st10"></a>q – veličina poprečnog preklopa snimaka izražena u decimalnom zapisu

<a id="cl2-st11"></a>s1, s2 – dimenzije snimka u pravcu podužnog, odnosno poprečnog preklopa;

- 37) „relativna visinska tačnost DVM-a” jeste mera odstupanja visinske razlike susednih tačaka izrađenog DVM-a u odnosu na visinsku razliku istih tačaka na referentnoj površi;
- 38) „srednja kvadratna greška položajnih koordinata (mE,mN)” jeste mera razlike između vrednosti koordinata tačaka merenih na proizvodu i njihovih vrednosti određenih na osnovu merenja na terenu ili na neki drugi način sa tačnošću većom ili jednakom zadatoj tačnosti proizvoda i računa se po formuli:

<a id="cl2-st12"></a>za E koordinatu:

<a id="cl2-st13"></a>za N koordinatu:

<a id="cl2-st14"></a>gde su:

<a id="cl2-st15"></a>n – broj tačaka koje učestvuju u kontroli proizvoda

<a id="cl2-st16"></a>Eim, Nim – koordinate kontrolne tačke merene na proizvodu

<a id="cl2-st17"></a>Eit, Nit – koordinate kontrolne tačke određene merenjem na terenu ili na neki drugi način sa tačnošću većom ili jednakom zadatoj tačnosti proizvoda;

- 39) „srednja kvadratna greška visina (mh)” jeste mera razlike između vrednosti visina kontrolnih tačaka merenih na proizvodu i njihovih vrednosti određenih merenjem na terenu ili na neki drugi način sa tačnošću većom ili jednakom zadatoj tačnosti proizvoda i računa se po formuli:

<a id="cl2-st18"></a>gde su:

<a id="cl2-st19"></a>n – broj tačaka koje učestvuju u kontroli proizvoda

<a id="cl2-st20"></a>him – visina kontrolne tačke merene na proizvodu

<a id="cl2-st21"></a>hio – visina kontrolne tačke određena merenjem na terenu ili na neki drugi način sa tačnošću većom ili jednakom zadatoj tačnosti proizvoda;

- 40) „struktura podataka DVM-a” predstavlja način uređenja, odnosno raspored visinskih tačaka i strukturnih linija koje čine određeni visinski model (nepravilni/selektivni raspored tačaka odnosno strukturnih linija, mreža tačaka nepravilnih trouglova – TIN (Triangulated Irregular Network), pravilna mreža tačaka (eng. grid), raspored tačaka po profilima i dr.);
- 41) „strukturne linije” jesu linije koje karakterišu visinsku strukturu površi od interesa i mogu biti izohipse (izohipsa – zatvorena kriva linija čije sve tačke imaju jednaku visinu) ili prelomne linije (linije kojima se definišu mesta u kojima površ menja pad, odnosno dolazi do promena u njenoj konfiguraciji);
- 42) „topografski objekti” jesu prirodni i izgrađeni objekti na zemljinoj površini, klasifikovani u odgovarajuće teme, prostorno geometrijski određeni u državnom referentnom sistemu i opisani atributima;
- 43) „CCNS” (Computer Controled Navigation System) – kompjuterski kontrolisani sistem za navigaciju kojim se vrši navođenje i pozicioniranje letelice;
- 44) „true ortofoto” jeste ortofoto kod koga su otklonjeni uticaji radijalnog pomeranja slike objekata, odnosno kod koga su objekti prevedeni u ortogonalnu projekciju;
- 45) „hot spots” jesu lokalne oblasti na snimku koje su značajno svetlije od ostalog sadržaja;
- 46) jesu projektnim zadatkom zadate srednje kvadratne greške položajnih koordinata DOF-a.

### II. TOPOGRAFSKI PREMER

#### 1. Državni referentni sistem i državna projekcija

###### Član 3

<a id="cl3-st1"></a>Topografski premer se vrši u državnom referentnom sistemu koji je definisan Zakonom o državnom premeru i katastru („Službeni glasnik RS”, br. 72/09, 18/10 i 65/13 – u daljem tekstu: Zakon) i podzakonskim aktom koji uređuje oblast osnovnih geodetskih radova.

<a id="cl3-st2"></a>Državna projekcija za Republiku Srbiju, shodno članu 34. Zakona, jeste konformna Univerzalna transverzalna Merkatorova projekcija – Universal Transverse Mercator (u daljem tekstu: UTM) na elipsoid GRS80.

<a id="cl3-st3"></a>Referentna površ u odnosu na koju se izražavaju visine je površ kvazigeoida.

#### 2. Topografski premer

###### Član 4

<a id="cl4-st1"></a>Topografski premer jeste geodetsko merenje topografskih objekata i terena propisanom klasom tačnosti, prikupljanje podataka o njihovim kvalitativnim i kvantitativnim osobinama i podataka o geografskim i drugim imenima.

<a id="cl4-st2"></a>Osnovna metoda geodetskog merenja topografskih objekata i terena jeste aerofotogrametrijska metoda.

<a id="cl4-st3"></a>Za geodetsko merenje topografskih objekata i terena mogu se koristiti i ostale geodetske metode merenja koje se primenjuju u državnom premeru.

<a id="cl4-st4"></a>Podaci topografskog premera su osnova za uspostavljanje i održavanje topografsko-kartografske baze podataka.

#### 3. Tehnička dokumentacija

###### Član 5

<a id="cl5-st1"></a>Tehnička dokumentacija za izvođenje geodetskih radova kod topografskog premera i izradu topografsko-kartografskih proizvoda izrađuje se u skladu sa Zakonom, podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije za izvođenje geodetskih radova i odredbama ovog pravilnika.

#### 4. Sadržaj i elaborat topografskog premera

###### Član 6

<a id="cl6-st1"></a>Topografski premer obuhvata pripremne radove, terensko određivanje dopunskih geodetskih tačaka, premer topografskih objekata i terena i obradu prikupljenih podataka premera, prikupljanje podataka o prirodnim i izgrađenim objektima i područjima i izradu elaborata topografskog premera.

<a id="cl6-st2"></a>Elaborat topografskog premera jeste skup dokumenata i podataka nastalih u postupku projektovanja i realizacije topografskog premera.

<a id="cl6-st3"></a>Na osnovu elaborata topografskog premera i podataka iz drugih izvora formira se osnovni topografski model i izrađuje digitalni model terena, digitalni ortofoto, osnovna državna karta i ostale karte.

#### 5. Prikupljanje podataka aerofotogrametrijskom metodom snimanja

###### Član 7

<a id="cl7-st1"></a>Aerofotogrametrijska metoda snimanja predstavlja postupak u kome se na osnovu fotogrametrijskih snimaka, nastalih snimanjem iz vazduha putem merne kamere ugrađene u trup aviona, prikupljaju geometrijski podaci o objektima ili pojavama na fizičkoj površi zemlje kroz primenu osnovnih tehnoloških principa fotogrametrije.

###### Član 8

<a id="cl8-st1"></a>Aerofotogrametrijsko snimanje teritorije Republike Srbije, u okviru topografskog premera, vrši se periodično, u skladu sa srednjoročnim programom i godišnjim planom radova Republičkog geodetskog zavoda (u daljem tekstu: Zavod).

<a id="cl8-st2"></a>Srednjoročnim programom i godišnjim planom radova Zavoda utvrđuju se, pored ostalog, područja i period njihovog snimanja.

###### Član 9 – 5.1. Tehnička dokumentacija

<a id="cl9-st1"></a>Projektni zadatak za izradu glavnog projekta topografskog premera aerofotogrametrijskom metodom, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije za izvođenje geodetskih radova, sadrži i:

- 1) opis područja sa topografskim karakteristikama;
- 2) namenu aerofotogrametrijskog snimanja;
- 3) razmeru snimanja (ms), odnosno rezoluciju snimka (rsnim) koji se odnose na srednju visinu terena područja koje je predmet snimanja;
- 4) spektralnu i radiometrijsku rezoluciju aerofotogrametrijskih snimaka;
- 5) karakteristike proizvoda koji se izrađuje na osnovu snimanja;
- 6) period i uslove realizacije snimanja.

###### Član 10

<a id="cl10-st1"></a>Za potrebe izrade glavnog projekta topografskog premera aerofotogrametrijskom metodom vrše se prethodni radovi koji obuhvataju prikupljanje geodetskih podloga (topografske karte, ortofoto, digitalni model terena) za područje koje je predmet snimanja, podataka o avionu, kameri i fotomaterijalu (ako se snimanje obavlja analognom kamerom), tačkama GNSS mreže, karakteristikama terena (osvetljenost u toku dana, kontrast među pojedinim kompleksima zemljišta, vegetacija) i dr.

###### Član 11

<a id="cl11-st1"></a>Glavni projekat topografskog premera aerofotogrametrijskom metodom, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije za izvođenje geodetskih radova, sadrži i:

- 1) karakteristike aviona;
- 2) vrstu aerofotogrametrijske kamere sa navedenim osnovnim karakteristikama (konstanta kamere, spektralna rezolucija, dimenzije snimaka i dr.);
- 3) karakteristike GPS/INS sistema;
- 4) karakteristike filma (ukoliko se snimanje obavlja analognom kamerom);
- 5) veličinu podužnog i poprečnog preklopa snimaka;
- 6) plan leta;
- 7) plan određivanja orijentacionih i kontrolnih tačaka;
- 8) plan fotosignalizacije orijentacionih i kontrolnih tačaka;
- 9) proračun parametara orijentacije snimaka sa prethodnom ocenom tačnosti;
- 10) kontrole kvaliteta, način njihovog sprovođenja i dozvoljene vrednosti odstupanja za svaku vrstu kontrole po fazama realizacije aerofotogrametrijske metode;
- 11) tehničke normative;
- 12) način organizacije i format podataka i način imenovanja fajlova.

###### Član 12

<a id="cl12-st1"></a>Tehnički izveštaj o izvršenim radovima iz glavnog projekta naročito sadrži:

- 1) izveštaj o kalibraciji kamere;
- 2) izveštaj o kalibraciji GPS/INS sistema;
- 3) izveštaj o realizaciji pripremnih radova;
- 4) izveštaj o izvršenoj proveri opreme i vremenskih uslova pre početka snimanja;
- 5) izveštaj o realizaciji aerofotogrametrijskog snimanja;
- 6) izveštaj o preliminarnoj kontroli podataka GPS/INS sistema i prikupljenih snimaka;
- 7) izveštaj o obradi prikupljenih podataka (izračunavanje inicijalne trajektorije, odnosno inicijalnih elemenata spoljašnje orijentacije snimaka, obrada digitalnih snimaka, obrada filma i izrada kontakt-kopija, skeniranje analognih snimaka);
- 8) izveštaj o izvršenim kontrolama kvaliteta realizovanog aerofotogrametrijskog snimanja i skeniranja;
- 9) izveštaj o određivanju orijentacionih i kontrolnih tačaka;
- 10) izveštaj o izvršenoj aerotriangulaciji.

##### 5.2. Tehnički normativi

###### Član 13 – 5.2.1. Kamere za aerofotogrametrijsko snimanje

<a id="cl13-st1"></a>Aerofotogrametrijsko snimanje može se vršiti analognom ili digitalnom aerofotogrametrijskom kamerom.

<a id="cl13-st2"></a>Za kameru kojom se realizuje aerofotogrametrijsko snimanje mora postojati izveštaj o izvršenoj kalibraciji koji ne sme biti stariji od dve godine.

<a id="cl13-st3"></a>Vrednost konstante kamere mora biti određena sa tačnošću 0,01 mm. Najveća dozvoljena distorzija je 0,01 mm.

<a id="cl13-st4"></a>Radiometrijska rezolucija kod digitalne kamere mora da bude jednaka ili veća od 12 bita po kanalu boje.

<a id="cl13-st5"></a>Ako se aerofotogrametrijsko snimanje za potrebe izrade true ortofotoa izvodi analognom kamerom, koriste se kamere odgovarajućih konstanti („uskougaone” ili „normalnougaone”).

###### Član 14 – 5.2.2. GPS/INS sistem

<a id="cl14-st1"></a>Za GPS/INS sistem mora da postoji izveštaj o izvršenoj kalibraciji (boresight i lever arm kalibracija) koji ne sme biti stariji od šest meseci.

<a id="cl14-st2"></a>Izveštaj o izvršenoj kalibraciji može se izraditi i na osnovu testiranja sistema na test-poligonu neposredno pre početka snimanja.

<a id="cl14-st3"></a>U slučaju da je posle kalibracije došlo do skidanja objektiva kamere ili se GPS/INS sistem ponovno ugrađuje, obavezna je ponovna kalibracija.

<a id="cl14-st4"></a>Zahtevana tačnost elemenata GPS/INS sistema data je u Tabeli 1.

<a id="cl14-st5"></a>Tabela 1.

<a id="cl14-st6"></a>Jedinica

<a id="cl14-st7"></a>Tačnost (karakteristika)

<a id="cl14-st8"></a>GPS

<a id="cl14-st9"></a>Položaj

<a id="cl14-st10"></a>0,3 m

<a id="cl14-st11"></a>Visina

<a id="cl14-st12"></a>0,3 m

<a id="cl14-st13"></a>Interval prikupljanja

<a id="cl14-st14"></a>1 s

<a id="cl14-st15"></a>IMU

<a id="cl14-st16"></a>Ugao Roll (oko X-ose)

<a id="cl14-st17"></a>0,015°

<a id="cl14-st18"></a>Ugao Pitch (oko Y-ose)

<a id="cl14-st19"></a>0,015°

<a id="cl14-st20"></a>Ugao Head (oko Z-ose)

<a id="cl14-st21"></a>0,035°

<a id="cl14-st22"></a>Interval prikupljanja

<a id="cl14-st23"></a>0,016 s

<a id="cl14-st24"></a>Kada je snimanje podržano GPS/INS sistemom period za realizaciju snimanja se bira kada je povoljan raspored GNSS satelita (da PDOP bude manji ili jednak 4) i njihov broj nije manji od pet.

###### Član 15 – 5.2.3. Aerofotogrametrijsko snimanje

<a id="cl15-st1"></a>Osnovno merilo kvaliteta aerofotogrametrijskog snimanja analognom kamerom predstavlja razmera snimanja (ms), dok je kod snimanja digitalnom kamerom osnovno merilo kvaliteta rezolucija snimka (rsnim).

<a id="cl15-st2"></a>Ukoliko se aerofotogrametrijsko snimanje izvodi analognom kamerom, razmera snimanja se određuje u zavisnosti od zahtevane tačnosti, načina obrade snimaka, karakteristika terena, vremenskih uslova i dr.

<a id="cl15-st3"></a>Ukoliko se aerofotogrametrijsko snimanje izvodi digitalnom kamerom, prostorna rezolucija snimka se određuje tako da ne bude veća od polovine dimenzije najmanjeg objekta koji se želi identifikovati.

<a id="cl15-st4"></a>Prostorna rezolucija snimka na osnovu kojeg se izrađuje proizvod (DOF, ortofoto mozaik i proizvodi daljinske detekcije) ne sme da bude veća od zadate prostorne rezolucije proizvoda.

<a id="cl15-st5"></a>Razlika u razmeri snimanja, odnosno rezoluciji digitalnih snimaka, usled visinskih razlika terena, ne sme biti veća od 15%, a izuzetno 20% za područja koja su glavnim projektom određena kao područja od manjeg interesa.

<a id="cl15-st6"></a>Broj snimaka koji odstupaju od projektovane razmere snimanja, odnosno čija se rezolucija razlikuje od projektovane, ne sme biti veći od 10%.

<a id="cl15-st7"></a>Realizovana visina leta ne sme da se razlikuje od projektovane više od 5%.

###### Član 16

<a id="cl16-st1"></a>Aerofotogrametrijsko snimanje zadatog područja obavlja se, po pravilu, jednom kamerom.

<a id="cl16-st2"></a>Ako se za aerofotogrametrijsko snimanje zadatog područja koriste dve ili više kamera, snimanje različitim kamerama mora obuhvatiti snimanje najmanje jedne zajedničke linije leta.

<a id="cl16-st3"></a>Snimanje jedne linije leta obavlja se istom kamerom.

<a id="cl16-st4"></a>Za realizaciju aerofotogrametrijskog snimanja koriste se avioni sa sposobnošću stabilnog leta na propisanim visinama.

###### Član 17

<a id="cl17-st1"></a>Ukoliko se pri aerofotogrametrijskom snimanju koristi GPS/INS sistem, prikupljaju se podaci GPS opažanja referentne GNSS stanice, podaci GPS opažanja sistema u avionu, kao i podaci opažanja IMU jedinice.

<a id="cl17-st2"></a>Maksimalni interval prikupljanja podataka GPS opažanja referentne GNSS stanice je 30 s. Maksimalni interval prikupljanja podataka GPS opažanja u avionu je 1 s. Trajanje opažanja GPS/INS sistema u avionu, pre i posle snimanja, mora biti duže od pet minuta.

<a id="cl17-st3"></a>GPS prijemnik prima podatke o fazama nosećeg signala na dve različite frekvencije u intervalu manjem od 1 s.

<a id="cl17-st4"></a>Prelet aviona za inicijalizaciju IMU jedinice, radi eliminisanja kumulativne greške, vrši se u vremenskim intervalima koji se određuju glavnim projektom u zavisnosti od specifikacije sistema koji se koristi.

###### Član 18

<a id="cl18-st1"></a>Aerofotogrametrijsko snimanje izvodi se, po pravilu, sa minimalnim podužnim preklopom snimaka p = 60% i minimalnim poprečnim preklopom q = 30%.

<a id="cl18-st2"></a>U zavisnosti od topografskih karakteristika terena, vrste proizvoda i vrednosti maksimalnog radijalnog pomeranja slike objekta, veličine podužnog i poprečnog preklopa mogu biti veće.

<a id="cl18-st3"></a>Odstupanje realizovanog podužnog preklopa snimaka od projektovanog ne sme biti veće od 5%, dok odstupanje realizovanog poprečnog preklopa snimaka ne sme biti veće od trećine projektovanog poprečnog preklopa.

<a id="cl18-st4"></a>Aerofotogrametrijsko snimanje za potrebe izrade true ortofotoa izvodi se sa minimalnim podužnim preklopom snimaka p = 80% i minimalnim poprečnim preklopom q = 80%, pri čemu odstupanje realizovanih preklopa snimaka od projektovanih ne sme biti veće od 5%.

<a id="cl18-st5"></a>Vrednost rotacije snimaka mora biti manja od 5° oko X i Y ose, odnosno 15° oko Z ose.

###### Član 19 – 5.2.4. Karakteristike filma

<a id="cl19-st1"></a>Kada se aerofotogrametrijsko snimanje izvodi analognom kamerom koristi se crno-beli ili film u boji.

<a id="cl19-st2"></a>Film mora imati stabilne dimenzije, visoku opštu osetljivost, dobru osetljivost na boje, oštru gradaciju i visoku moć razlučivanja.

<a id="cl19-st3"></a>Opšta osetljivost filma mora biti u rasponu od 50 do 400 ASA.

<a id="cl19-st4"></a>Rezolucija filma mora biti veća od 40 linija po jednom milimetru.

<a id="cl19-st5"></a>Film se upotrebljava i čuva prema uputstvu proizvođača.

###### Član 20 – 5.2.5. Period i uslovi snimanja

<a id="cl20-st1"></a>Aerofotogrametrijsko snimanje, po pravilu, vrši se u periodu najmanje vegetacije (rano proleće ili kasna jesen) i tokom dana kada su senke najmanje.

<a id="cl20-st2"></a>Minimalna vrednost ugla sunca prilikom aviosnimanja je 30º iznad horizonta.

<a id="cl20-st3"></a>Uslovi snimanja treba da budu takvi da ugao sunčevih zraka u odnosu na pravac i vreme leta budu prihvatljivi u smislu izbegavanja preteranih odsjaja i obezbeđivanja optimalnog kontrasta na snimcima.

<a id="cl20-st4"></a>Atmosferski uslovi treba da budu stabilni bez pojave jakog vetra, oblačnosti, magle, isparenja i sličnih pojava koje utiču na kvalitet snimaka.

<a id="cl20-st5"></a>Ukoliko nad područjem koje je predmet snimanja postoje oblaci ili senke od oblaka, snimanje se ne vrši.

<a id="cl20-st6"></a>Izuzetno od stava 5. ovog člana, zbog topografskih karakteristika područja koje se snima, dozvoljeno je postojanje oblaka ili senki od oblaka na snimcima, i to najviše do 5% od ukupnog broja snimaka.

<a id="cl20-st7"></a>Period i uslovi snimanja definišu se projektnim zadatkom u zavisnosti od namene aerofotogrametrijskog snimanja i karakteristika proizvoda koji se izrađuje na osnovu snimanja.

###### Član 21 – 5.2.6. Plan leta

<a id="cl21-st1"></a>Izrada plana leta obuhvata definisanje redova snimanja u državnom referentnom sistemu i pratećih parametara aerofotogrametrijskog snimanja.

<a id="cl21-st2"></a>Plan leta se sastoji iz numeričkog i grafičkog dela, koji mogu biti u analognom ili digitalnom obliku.

###### Član 22

<a id="cl22-st1"></a>Numerički deo plana leta obuhvata računanje elemenata datih u Tabeli 2.

<a id="cl22-st2"></a>Tabela 2.

<a id="cl22-st3"></a>Elementi plana leta

<a id="cl22-st4"></a>Način računanja

<a id="cl22-st5"></a>Analogna kamera

<a id="cl22-st6"></a>Digitalna kamera

<a id="cl22-st7"></a>Relativna visina leta

<a id="cl22-st8"></a>hl = ms× ccam

<a id="cl22-st9"></a>hl = (rsnim × ccam)/rcam

<a id="cl22-st10"></a>Apsolutna visina leta

<a id="cl22-st11"></a>ho = ht + hl

<a id="cl22-st12"></a>Dimenzije zahvatanja

<a id="cl22-st13"></a>terena snimkom

<a id="cl22-st14"></a>S = S’ × ms

<a id="cl22-st15"></a>Sa = Pa × rsnim ; Sb = Pb × rsnim

<a id="cl22-st16"></a>Površina terena zahvaćena jednim snimkom

<a id="cl22-st17"></a>P = S2

<a id="cl22-st18"></a>P = Sa × Sb

<a id="cl22-st19"></a>Dimenzije baze na terenu (osim za linijske senzore)

<a id="cl22-st20"></a>b = S × (1 – p/100)

<a id="cl22-st21"></a>b = Sa × (1 – p/100)

<a id="cl22-st22"></a>Dimenzije razmaka između redova na terenu

<a id="cl22-st23"></a>a = S × (1 – q/100)

<a id="cl22-st24"></a>a = Sb × (1 – q/100)

<a id="cl22-st25"></a>Površina efektivnog stereo područja (osim za linijske senzore)

<a id="cl22-st26"></a>Ps = a × b

<a id="cl22-st27"></a>Broj modela u redu (osim za linijske senzore)

<a id="cl22-st28"></a>nm = D/b + 1

<a id="cl22-st29"></a>Broj snimaka u redu (osim za linijske senzore)

<a id="cl22-st30"></a>ns = nm + 1

<a id="cl22-st31"></a>Broj redova u bloku

<a id="cl22-st32"></a>nr = Š/a + 1

<a id="cl22-st33"></a>Vremenski interval između ekspozicija (osim za linijske senzore)

<a id="cl22-st34"></a>t[s] = b[m] / V[m/s] > 2,0

<a id="cl22-st35"></a>Za računanje elemenata plana leta iz Tabele 2. koriste se sledeći parametri:

<a id="cl22-st36"></a>ms – imenilac razmere snimanja;

<a id="cl22-st37"></a>ccam – konstanta kamere;

<a id="cl22-st38"></a>rsnim – rezolucija snimka;

<a id="cl22-st39"></a>rcam – rezolucija kamere;

<a id="cl22-st40"></a>ht – nadmorska visina terena;

<a id="cl22-st41"></a>Pa – broj piksela digitalnog snimka u pravcu ose snimanja;

<a id="cl22-st42"></a>Pb – broj piksela digitalnog snimka upravno na pravac ose snimanja;

<a id="cl22-st43"></a>p – veličina podužnog preklopa u procentima;

<a id="cl22-st44"></a>q – veličina poprečnog preklopa u procentima;

<a id="cl22-st45"></a>D – dužina reda;

<a id="cl22-st46"></a>Š – širina bloka (merena upravno na pravac projektovanja redova);

<a id="cl22-st47"></a>V – brzina kretanja aviona.

<a id="cl22-st48"></a>Parametri iz stava 2. ovog člana definišu se u skladu sa zahtevima iz projektnog zadatka.

###### Član 23

<a id="cl23-st1"></a>Kao podloga za izradu grafičkog dela plana leta mogu se koristiti topografske karte čija je razmera do pet puta sitnija od razmere snimanja, kao i digitalni ortofoto sa visinskom predstavom terena.

<a id="cl23-st2"></a>Grafički deo plana leta naročito sadrži:

- 1) granicu područja za koje se vrši snimanje;
- 2) redove snimanja sa definisanim pravcima leta;
- 3) oznake redova snimanja;
- 4) početak i kraj reda snimanja;
- 5) položaj planiranih projekcionih centara snimaka u okviru svakog reda (osim za linijske senzore);
- 6) ukupan broj snimaka za svaki red (osim za linijske senzore);
- 7) apsolutnu visinu leta za svaki red.

###### Član 24

<a id="cl24-st1"></a>Plan leta se izrađuje tako da područje snimanja bude u potpunosti obuhvaćeno bez obzira na njegove topografske karakteristike.

<a id="cl24-st2"></a>Red snimanja se planira tako da se snimanje izvrši na istoj apsolutnoj visini u odnosu na referentnu površ.

<a id="cl24-st3"></a>Apsolutna visina leta definiše se u odnosu na srednju vrednost visina na području obuhvaćenom redom snimanja.

<a id="cl24-st4"></a>U zavisnosti od konfiguracije terena i granice područja snimanja, mogu se planirati dodatni poprečni ili kosi redovi snimanja.

<a id="cl24-st5"></a>Ukoliko se red snima iz dva ili više puta, delovi reda moraju imati preklapanje od najmanje dva modela.

<a id="cl24-st6"></a>Prilikom izrade plana leta mora se predvideti snimanje najmanje jednog modela izvan granica područja, na početku i kraju svakog reda.

###### Član 25

<a id="cl25-st1"></a>Za izvođenje aerofotogrametrijskog snimanja digitalnom kamerom uz korišćenje GPS/INS sistema, koristi se mreža permanentnih GNSS stanica nacionalne referentne mreže (AGROS).

<a id="cl25-st2"></a>Rastojanje između letelice i permanentne GNSS stanice u svakoj tački snimanja (računajući i okret letelice) ne sme biti veće od 50 kilometara.

<a id="cl25-st3"></a>Za izvođenje aerofotogrametrijskog snimanja koriste se najmanje dve permanentne GNSS stanice.

<a id="cl25-st4"></a>Ukoliko se postojeće permanentne GNSS stanice ne nalaze na propisanom rastojanju od letelice i u propisanom broju, postavljaju se privremene GNSS stanice.

<a id="cl25-st5"></a>Pozicija privremene GNSS stanice određuje se tako da se obezbedi kvalitetan prijem signala GNSS satelita, kao i fiksiranje antene prijemnika.

<a id="cl25-st6"></a>Nagib letelice pri okretu za snimanje sledećeg reda ne sme biti veći od 20°.

###### Član 26 – 5.2.7. Plan određivanja orijentacionih i kontrolnih tačaka

<a id="cl26-st1"></a>Plan određivanja orijentacionih i kontrolnih tačaka izrađuje se u zavisnosti od karakteristika područja obuhvaćenog snimanjem, plana leta i karakteristika proizvoda koji se izrađuje na osnovu snimanja.

<a id="cl26-st2"></a>Plan određivanja orijentacionih i kontrolnih tačaka obuhvata:

- 1) definisanje broja i rasporeda tačaka u okviru aerofotogrametrijskog bloka;
- 2) određivanje tipa (visinska, položajna ili potpuna) i vrste (fotosignalisane ili tačke topografskog detalja) tačaka;
- 3) definisanje tačnosti, metode i načina određivanja koordinata tačaka;
- 4) izradu pregledne skice rasporeda orijentacionih i kontrolnih tačaka.

###### Član 27

<a id="cl27-st1"></a>Kod aerofotogrametrijskog snimanja bez podrške GPS/INS sistema orijentacione tačke na periferiji bloka (potpune) određuju se tako da njihovo međusobno rastojanje ne bude veće od dve dužine baze (b), a unutar bloka (visinske) da ne bude veće od četiri dužine baze.

<a id="cl27-st2"></a>Visinske orijentacione tačke unutar bloka raspoređuju se po profilima upravno na pravac leta aviona.

<a id="cl27-st3"></a>Kontrolne tačke se raspoređuju ravnomerno u bloku, tako da ne budu pozicionirane u blizini orijentacionih tačaka.

<a id="cl27-st4"></a>Broj kontrolnih tačaka mora biti minimalno 20% od ukupnog broja orijentacionih tačaka.

###### Član 28

<a id="cl28-st1"></a>Ukoliko se aerofotogrametrijsko snimanje realizuje uz podršku GPS/INS sistema, orijentacione (potpune) tačke se postavljaju u uglovima i na sredini bloka, kao i na mestima svake veće promene u geometriji bloka.

<a id="cl28-st2"></a>Kod blokova pravilne geometrije minimalni broj orijentacionih tačaka je pet, dok je kod blokova nepravilne geometrije deset.

<a id="cl28-st3"></a>Kontrolne tačke se raspoređuju ravnomerno u bloku, tako da ne budu pozicionirane u blizini orijentacionih tačaka i njihov broj je jednak broju orijentacionih tačaka.

###### Član 29

<a id="cl29-st1"></a>Zbog mogućeg oštećenja fotosignala orijentacionih i kontrolnih tačaka, zaklonjenosti u trenutku snimanja ili grešaka snimljenog materijala, u okviru plana određivanja orijentacionih i kontrolnih tačaka, po pravilu, definiše se po jedna pomoćna tačka za svaku orijentacionu i kontrolnu tačku na rastojanju do 50 m.

<a id="cl29-st2"></a>Određivanje, označavanje i fotosignalizacija pomoćnih tačaka vrši se na isti način kao i orijentacione i kontrolne tačke.

###### Član 30

<a id="cl30-st1"></a>Položaj orijentacionih tačaka u okviru aerofotogrametrijskog bloka, kad god je to moguće, bira se tako da one budu na području poprečnog preklopa radi postizanja bolje stabilnosti geometrije bloka i uspostavljanja bolje prostorne veze koordinatnog sistema bloka sa državnim referentnim sistemom.

###### Član 31

<a id="cl31-st1"></a>U okviru plana određivanja orijentacionih i kontrolnih tačaka definišu se jedinstvene oznake svih orijentacionih i kontrolnih tačaka u okviru aerofotogrametrijskog bloka.

###### Član 32

<a id="cl32-st1"></a>Pregledna skica rasporeda orijentacionih i kontrolnih tačaka izrađuje se na topografskim podlogama istih karakteristika kao i za grafički deo plana leta i naročito sadrži:

- 1) granicu područja za koje se vrši snimanje;
- 2) redove snimanja sa oznakama redova;
- 3) položaj projekcionih centara snimaka u okviru svakog reda (osim kod linijskih senzora);
- 4) granicu obuhvata svakog pojedinačnog snimka sa naglašenom granicom bloka;
- 5) položaj orijentacionih i kontrolnih tačaka označen odgovarajućim simbolom;
- 6) jedinstvene oznake svih tačaka.

###### Član 33

<a id="cl33-st1"></a>Kao orijentacione i kontrolne tačke mogu se koristiti i tačke topografskog detalja pod uslovom da se mogu nedvosmisleno identifikovati na snimcima, odnosno u stereoskopskom režimu apsolutno orijentisanog aerofotogrametrijskog bloka (u daljem tekstu: stereomodel), u okviru zahtevane tačnosti određivanja orijentacionih i kontrolnih tačaka.

<a id="cl33-st2"></a>Ukoliko se za orijentacione i kontrolne tačke koriste tačke topografskog detalja, plan njihovog određivanja definiše se posle realizovanog aerofotogrametrijskog snimanja.

<a id="cl33-st3"></a>Pri izboru topografskog detalja za orijentacione i kontrolne tačke potrebno je da tačke budu u ravni terena, da su pristupačne za merenje i da se mogu nedvosmisleno identifikovati na terenu i na postojećim geodetskim podlogama.

###### Član 34

<a id="cl34-st1"></a>Koordinate orijentacionih i kontrolnih tačaka moraju da budu određene sa najmanje trostruko većom tačnošću od zadate tačnosti (položajne i/ili visinske) proizvoda koji se izrađuje.

###### Član 35

<a id="cl35-st1"></a>Kao orijentacione i kontrolne tačke mogu se koristiti i tačke korišćene za potrebe prethodnih aerofotogrametrijskih snimanja istog područja, ako se mogu jasno identifikovati na snimcima novog snimanja i ako su im koordinate određene u skladu sa zahtevanom tačnošću proizvoda koji se izrađuje.

###### Član 36

<a id="cl36-st1"></a>U postupku izrade plana određivanja orijentacionih i kontrolnih tačaka neophodno je izvršiti prethodnu ocenu tačnosti određivanja njihovih koordinata.

<a id="cl36-st2"></a>Izbor metode i načina određivanja koordinata orijentacionih i kontrolnih tačaka mora biti u skladu sa zahtevanom tačnošću.

###### Član 37 – 5.2.8. Plan fotosignalizacije

<a id="cl37-st1"></a>Fotosignalizacija orijentacionih i kontrolnih tačaka izvodi se neposredno pre aerofotogrametrijskog snimanja i održava se do realizacije aerofotogrametrijskog snimanja.

###### Član 38

<a id="cl38-st1"></a>Fotosignalizacija orijentacionih i kontrolnih tačaka vrši se u ravni terena, pri čemu fotosignal mora biti vidljiv iz vazduha.

<a id="cl38-st2"></a>U slučaju zaklonjenosti tačke, fotosignal se može postaviti ekscentrično u krugu prečnika do 50 m, na mestu koje je dobro vidljivo iz vazduha, pristupačno za merenje i zaštićeno od uništenja.

###### Član 39

<a id="cl39-st1"></a>Fotosignali moraju biti oštrih ivica, dobro vidljivi, postojani i kontrastne boje u odnosu na okolni detalj.

<a id="cl39-st2"></a>Dimenzije i oblik fotosignala dati su u Prilogu 1, koji je odštampan uz ovaj pravilnik i čini njegov sastavni deo.

<a id="cl39-st3"></a>Najmanja dozvoljena stranica kvadrata je 0,20 m, bez obzira na razmeru snimanja i vrstu kamere.

###### Član 40 – 5.2.9. Pripremni radovi

<a id="cl40-st1"></a>Pre početka aerofotogrametrijskog snimanja obavljaju se pripremni radovi koji obuhvataju pripremu terena i obezbeđivanje vidljivosti fotosignala, fotosignalizaciju tačaka i prikupljanje podataka neophodnih za definisanje položaja tačaka u skladu sa planom određivanja orijentacionih i kontrolnih tačaka i planom fotosignalizacije.

<a id="cl40-st2"></a>Da bi se obezbedila vidljivost fotosignala potrebno je očistiti okolno rastinje tako da ugao vidljivosti bude veći od 45°, računajući od zenita.

###### Član 41

<a id="cl41-st1"></a>Posle postavljanja fotosignala za svaku orijentacionu i kontrolnu tačku izrađuje se zapisnik o izvršenoj fotosignalizaciji koji obavezno sadrži fotografiju lokacije i skicu opisa položaja sa opisom fotosignala.

<a id="cl41-st2"></a>Ukoliko je tačka signalisana ekscentrično prilikom postavljanja fotosignala, mere se elementi ekscentričnosti radi određivanja položaja ekscentrične signalisane tačke.

<a id="cl41-st3"></a>Zapisnik o fotosignalizaciji dat je u Prilogu 2, koji je odštampan uz ovaj pravilnik i čini njegov sastavni deo.

###### Član 42

<a id="cl42-st1"></a>Posle završenih pripremnih radova izrađuje se izveštaj koji naročito sadrži:

- 1) osnovne informacije o vrsti, obimu i načinu realizacije poslova koji obuhvataju pripremu terena;
- 2) osnovne informacije o realizovanom planu fotosignalizacije uz obrazloženje o razlozima odstupanja od planirane fotosignalizacije;
- 3) zapisnik o izvršenoj fotosignalizaciji;
- 4) elaborat o izračunavanju elemenata ekscentriciteta.

###### Član 43 – 5.2.10. Realizacija aerofotogrametrijskog snimanja

<a id="cl43-st1"></a>Neposredno pre početka aerofotogrametrijskog snimanja vrši se provera opreme, sistema za globalno pozicioniranje i vremenskih uslova o čemu se izrađuje izveštaj.

###### Član 44

<a id="cl44-st1"></a>O realizaciji aerofotogrametrijskog snimanja izrađuje se izveštaj koji, pored opštih informacija o području snimanja, korišćenoj opremi i fotomaterijalu, naročito sadrži:

- 1) oznaku reda snimanja;
- 2) broj prvog snimka u redu (osim za linijske senzore);
- 3) vreme početka prikupljanja snimaka za svaki red;
- 4) broj poslednjeg snimka u redu (osim za linijske senzore);
- 5) vreme prestanka prikupljanja snimaka;
- 6) ugao sunca i informacije o kvalitetu GPS podataka (PDOP, broj satelita i dr.);
- 7) vreme ekspozicije (osim za linijske senzore).

<a id="cl44-st2"></a>Ako je jedan red snimanja podeljen na više delova, broju reda se dodaju slovne oznake po abecednom redu.

<a id="cl44-st3"></a>Ako se aerofotogrametrijsko snimanje vrši analognom kamerom, izveštaj treba da sadrži, pored elemenata iz stava 1. ovog člana, i broj i tip filma.

###### Član 45

<a id="cl45-st1"></a>Ukoliko u toku aerofotogrametrijskog snimanja dođe do pojava koje onemogućavaju njegovu adekvatnu realizaciju na većem delu ili u potpunosti, snimanje se prekida uz navođenje razloga za njegovo prekidanje u izveštaju iz člana 44. ovog pravilnika.

<a id="cl45-st2"></a>U slučaju iz stava 1. ovog člana, snimanje je neophodno nastaviti u što kraćem vremenskom intervalu.

<a id="cl45-st3"></a>Ako se dva susedna reda ne snimaju istog dana, doba dana u kojem se snimanje nastavlja treba da bude isto, ukoliko glavnim projektom nije drugačije određeno.

###### Član 46

<a id="cl46-st1"></a>Ako je snimanje obavljeno digitalnom kamerom uz podršku GPS/INS sistema, odmah posle realizacije aerofotogrametrijskog snimanja vrši se preliminarna kontrola podataka GPS/INS sistema, koja obuhvata:

- 1) kontrolu intervala prikupljanja podataka;
- 2) proveru postojanja prekida u prikupljanju podataka;
- 3) kontrolu pokrivenosti područja od interesa podacima;
- 4) proveru da Rinex fajl sadrži podatak o visini antene;
- 5) proveru da Rinex fajl sadrži zvanične koordinate permanentne GNSS stanice;
- 6) proveru minimalnog broja satelita pri snimanju i vrednost PDOP-a.

###### Član 47

<a id="cl47-st1"></a>Na osnovu podataka GPS jedinice i drugih informacija prikupljenih pre i tokom snimanja (DMT, CCNS fajlovi, ugao sunca) računaju se parametri realizovanog plana leta, i to:

- 1) preliminarne koordinate projekcionih centara, odnosno trajektorija;
- 2) rezolucija snimaka;
- 3) veličina preklopa između susednih snimaka.

<a id="cl47-st2"></a>Na osnovu parametara iz stava 1. ovog člana izrađuje se grafički deo realizovanog plana leta, koji naročito sadrži:

- 1) granicu područja snimanja;
- 2) redove snimanja sa oznakama i realizovanim pravcima leta;
- 3) položaj projekcionih centara snimaka i brojeve snimaka u okviru svakog reda (osim za linijske senzore);
- 4) ukupan broj snimaka za svaki red (osim za linijske senzore);
- 5) realizovanu apsolutnu visinu leta za svaki red.

<a id="cl47-st3"></a>Grafički deo realizovanog plana leta izrađuje se na geodetskim podlogama koje imaju iste karakteristike kao i geodetske podloge korišćene za izradu grafičkog dela plana leta.

<a id="cl47-st4"></a>Parametri iz stava 1. ovog člana upoređuju se sa vrednostima parametara iz plana leta, vrši se provera pokrivenosti područja podacima, kompletnosti i ispravnosti prikupljenih podataka i evidentiraju se eventualni nedostaci.

###### Član 48

<a id="cl48-st1"></a>Preliminarna kontrola prikupljenih snimaka obuhvata proveru:

- 1) kompletnosti i kontinuiranosti snimaka;
- 2) postojanja neophodnog broja fajlova za svaki snimak;
- 3) postojanja oblaka, senki, izmaglice i dr. na snimcima;
- 4) kvaliteta radiometrije prikupljenih podataka (postojanje previše svetlih objekata i dr.).

###### Član 49

<a id="cl49-st1"></a>Ako se preliminarnim kontrolama podataka realizovanog aerofotogrametrijskog snimanja utvrde propusti, greške ili nedostaci, isti se moraju otkloniti ponovnim snimanjem.

<a id="cl49-st2"></a>O izvršenim preliminarnim kontrolama podataka GPS/INS sistema i prikupljenih snimaka izrađuje se izveštaj koji sadrži i grafički deo realizovanog plana leta.

###### Član 50 – 5.2.11. Obrada prikupljenih podataka

<a id="cl50-st1"></a>Posle obavljene preliminarne kontrole podataka GPS/INS sistema računa se optimalna inicijalna trajektorija aerofotogrametrijskog snimanja, odnosno računanje inicijalnih vrednosti elemenata spoljašnje orijentacije snimaka (koordinate projekcionih centara i elementi prostorne orijentacije snimaka oko X, Y i Z ose – ω, φ i κ).

<a id="cl50-st2"></a>Ukoliko se postojeće permanentne GNSS stanice ne nalaze na propisanom rastojanju od letelice, glavnim projektom se definiše korišćenje virtuelne stanice, kao i način njenog određivanja.

<a id="cl50-st3"></a>Za potrebe kontrole vrši se nezavisno računanje inicijalne trajektorije korišćenjem podataka druge permanentne GNSS stanice na odabranom delu područja obuhvaćenog aerofotogrametrijskim snimanjem.

<a id="cl50-st4"></a>O računanju inicijalne trajektorije, odnosno inicijalnih vrednosti elemenata spoljašnje orijentacije snimaka izrađuje se izveštaj, koji je sastavni deo izveštaja o obradi prikupljenih podataka.

###### Član 51

<a id="cl51-st1"></a>Posle obavljene preliminarne kontrole snimaka prikupljenih digitalnom aerofotogrametrijskom kamerom vrši se njihova obrada, koja kod primene površinskih senzora obuhvata:

- 1) objedinjavanje snimaka panhromatskog kanala u jedan snimak;
- 2) objedinjavanje snimaka multispektralnih kanala u jedan snimak;
- 3) geometrijsku i radiometrijsku kalibraciju snimaka;
- 4) spajanje panhromatskih snimaka visoke rezolucije i multispektralnih snimaka niže rezolucije u četvorokanalne ili trokanalne kolor i kolor infracrvene snimke (eng. pansharpening);
- 5) poboljšanje radiometrijskih karakteristika snimaka u odnosu na najtamnije i najsvetlije oblasti u bloku;
- 6) konvertovanje snimaka u nekomprimovani TIFF format radiometrijske rezolucije od najmanje 8 bita po kanalu boje.

###### Član 52

<a id="cl52-st1"></a>Ukoliko se za aerofotogrametrijsko snimanje koriste linijski senzori, obrada snimaka ne obuhvata „pansharpening” i radiometrijsku korekciju, već samo geometrijsku korekciju snimaka.

###### Član 53

<a id="cl53-st1"></a>Standardna oznaka fajla digitalnog aerofotogrametrijskog snimka obavezno sadrži oznaku reda i broj snimka u okviru reda.

<a id="cl53-st2"></a>Za svaki skup digitalnih aerofotogrametrijskih snimaka, koji imaju identične karakteristike, izrađuje se fajl koji sadrži metapodatke.

<a id="cl53-st3"></a>O izvršenoj obradi digitalnih aerofotogrametrijskih snimaka izrađuje se izveštaj koji je sastavni deo izveštaja o obradi prikupljenih podataka.

###### Član 54

<a id="cl54-st1"></a>Ukoliko je aerofotogrametrijsko snimanje izvršeno analognom aerofotogrametrijskom kamerom, odmah po završetku snimanja vrši se razvijanje filma, izrađuju se kontakt kopije i obavlja se kontrola realizovanog snimanja.

###### Član 55

<a id="cl55-st1"></a>Film je potrebno razviti tako da snimljeni detalji i svi podaci koje beleži senzor budu jasno vidljivi.

<a id="cl55-st2"></a>Na kontakt kopiju se u postupku fotografske obrade prenose sve informacije sadržane na filmu (rubne markice, merači, brojevi snimaka, konstanta kamere i dr.).

<a id="cl55-st3"></a>O izvršenoj obradi filma i izradi kontakt kopija izrađuje se izveštaj koji je sastavni deo izveštaja o obradi prikupljenih podataka.

###### Član 56

<a id="cl56-st1"></a>Prilikom obrade filma na svakom kraju rolne ostavlja se po jedan metar praznog filma, kako ne bi došlo do oštećenja filma prilikom čuvanja. Na krajevima filma se unose osnovne informacije o projektu (naziv područja, datum snimanja, razmera snimanja, broj redova, broj snimaka i dr.).

<a id="cl56-st2"></a>Svaka rolna obrađenog filma zasebno se čuva u kutiji za film u kojoj se film fiksira na odgovarajući način.

###### Član 57 – 5.2.12. Skeniranje analognih snimaka

<a id="cl57-st1"></a>Skeniranje analognih snimaka vrši se skeniranjem filma na fotogrametrijskim skenerima.

<a id="cl57-st2"></a>Pre svakog skeniranja neophodno je izvršiti kalibraciju skenera u skladu sa specifikacijom proizvođača.

<a id="cl57-st3"></a>Tačnost skeniranja mora biti jednaka ili bolja od 1/3 rezolucije skeniranja, pri čemu rezolucija skeniranja ne sme biti veća od 25 µm.

###### Član 58

<a id="cl58-st1"></a>Prilikom skeniranja filma potrebno je otkloniti nečistoće sa filma i skenera i čvrsto fiksirati film na odgovarajuće postolje kako ne bi došlo do mehaničke distorzije.

<a id="cl58-st2"></a>Kada je aerofotogrametrijsko snimanje realizovano u smeru istok–zapad, odnosno zapad–istok prilikom skeniranja potrebno je da skenirani snimci budu orijentisani „sever – gore”.

<a id="cl58-st3"></a>Snimak se skenira zajedno sa okvirnim delom (rubne markice, merači, brojevi snimaka, informacije o konstanti kamere i dr.).

<a id="cl58-st4"></a>Vrednost radiometrijske rezolucije skeniranih snimaka ne sme biti manja od 8 bita po kanalu boje.

<a id="cl58-st5"></a>O izvršenim procesima pri skeniranju analognih snimaka izrađuje se izveštaj koji je sastavni deo izveštaja o obradi prikupljenih podataka.

###### Član 59

<a id="cl59-st1"></a>Skenirani snimci jesu nekomprimovani rasterski fajlovi u TIFF formatu, čije ime obavezno sadrži oznaku reda leta i broj snimka u okviru reda.

<a id="cl59-st2"></a>Za svaki skup snimaka iz stava 1. ovog člana, koji imaju identične karakteristike, izrađuje se fajl koji sadrži metapodatke.

###### Član 60 – 5.2.13. Kontrola kvaliteta realizovanog aerofotogrametrijskog snimanja i skeniranja

<a id="cl60-st1"></a>Kontrola kvaliteta realizovanog aerofotogrametrijskog snimanja i skeniranja obuhvata:

- 1) kontrolu parametara realizovanog aerofotogrametrijskog snimanja;
- 2) kontrolu podataka GPS/INS sistema;
- 3) kontrolu aerofotogrametrijskih snimaka;
- 4) kontrolu skeniranja analognih snimaka.

<a id="cl60-st2"></a>O izvršenim kontrolama iz stava 1. ovog člana izrađuju se izveštaji koji naročito sadrže:

- 1) predmet kontrole;
- 2) obim kontrole (veličina uzorka ili kompletno);
- 3) način sprovođenja kontrole;
- 4) činjenice utvrđene prilikom kontrole;
- 5) ispunjenost kriterijuma prihvatljivosti;
- 6) mere za otklanjanje nedostataka;
- 7) priloge;
- 8) datum kontrole;
- 9) podatke o licu koje je izvršilo kontrolu.

###### Član 61

<a id="cl61-st1"></a>Kontrola parametara realizovanog aerofotogrametrijskog snimanja naročito obuhvata:

- 1) kontrolu uslova realizovanog snimanja (period snimanja, ugao sunca, doba dana, podatke iz protokola leta, atmosferske uslove i dr.);
- 2) kontrolu izveštaja o izvršenoj kalibraciji korišćene kamere;
- 3) kontrolu realizovanih redova leta;
- 4) kontrolu pokrivenosti područja i pozicije projekcionih centara, odnosno linija snimanja;
- 5) kontrolu realizovane visine leta;
- 6) kontrolu realizovanog podužnog (kod površinskih senzora) i poprečnog preklopa između snimaka.

###### Član 62

<a id="cl62-st1"></a>Kontrola podataka GPS/INS sistema naročito obuhvata:

- 1) kontrolu uslova prilikom prikupljanja podataka (vrsta opreme, prijem signala u avionu i na GNSS permanentnoj stanici, konstelacija satelita i dr.);
- 2) kontrolu izveštaja o izvršenoj kalibraciji korišćenog GPS/INS sistema;
- 3) kontrolu kompletnosti i tačnosti podataka GPS/INS sistema;
- 4) kontrolu procesa određivanja inicijalne trajektorije, odnosno inicijalnih vrednosti elemenata spoljašnje orijentacije snimaka i njihovog kvaliteta.

###### Član 63

<a id="cl63-st1"></a>Kontrola aerofotogrametrijskih snimaka naročito obuhvata:

- 1) kontrolu kompletnosti podataka;
- 2) kontrolu formata digitalnog snimka;
- 3) kontrolu veličine rasterskog fajla digitalnog snimka kod površinskih senzora;
- 4) kontrolu rezolucije snimaka, odnosno razmere snimaka;
- 5) kontrolu ispravnosti fotografske obrade analognih snimaka;
- 6) kontrolu ispravnosti podataka registrovanih na okvirnom delu snimka kod analognih snimaka;
- 7) kontrolu postojanja oblaka, izmaglice, senki od oblaka, snega i sl.;
- 8) kontrolu geometrijskih deformacija snimaka (blur efekat i sl.);
- 9) kontrolu postojanja oštećenja na snimcima;
- 10) kontrolu radiometrijskog kvaliteta snimaka (kvalitet i ujednačenost boja, osvetljenost, radiometrijska rezolucija i analiza histograma).

###### Član 64

<a id="cl64-st1"></a>Kontrola kvaliteta skeniranja naročito obuhvata:

- 1) kontrolu kompletnosti podataka;
- 2) kontrolu izveštaja o izvršenoj kalibraciji skenera;
- 3) kontrolu ispravnosti podataka registrovanih na okvirnom delu snimka (rubne markice, broj snimka, konstanta kamere i dr.);
- 4) kontrolu postojanja nečistoće i distorzije snimaka;
- 5) kontrolu radiometrijskog kvaliteta snimaka (kvalitet i ujednačenost boja, osvetljenost, radiometrijska rezolucija).

###### Član 65 – 5.2.14. Određivanje orijentacionih i kontrolnih tačaka

<a id="cl65-st1"></a>Identifikacija fotosignalisanih orijentacionih i kontrolnih tačaka vrši se posle izvedenog aerofotogrametrijskog snimanja na digitalnim snimcima ili kontakt-kopijama.

<a id="cl65-st2"></a>U slučaju da se fotosignalisane orijentacione, kontrolne i pomoćne tačke opisane u članu 29. ovog pravilnika, ne mogu identifikovati usled zaklonjenosti ili oštećenja fotosignala, na tom području se kao orijentacione i kontrolne tačke biraju tačke topografskog detalja.

<a id="cl65-st3"></a>Izbor tačaka topografskog detalja za orijentacione i kontrolne tačke vrši se i kada fotosignalizacija orijentacionih i kontrolnih tačaka nije planirana glavnim projektom.

<a id="cl65-st4"></a>Izbor tačaka topografskog detalja za orijentacione i kontrolne tačke zavisi od rezolucije snimaka i mora biti u skladu sa zahtevanom tačnošću proizvoda koji se izrađuje na osnovu snimanja.

###### Član 66

<a id="cl66-st1"></a>Na području koje je snimljeno u toku jednog dana mora se nalaziti najmanje jedna orijentaciona tačka.

<a id="cl66-st2"></a>Kada se na području iz stava 1. ovog člana ne nalazi nijedna fotosignalisana orijentaciona tačka, potrebno je odrediti dopunsku orijentacionu tačku kao tačku topografskog detalja.

###### Član 67

<a id="cl67-st1"></a>Elaborat o određivanju orijentacionih i kontrolnih tačaka sadrži:

- 1) zapisnik o izvršenoj fotosignalizaciji, odnosno izboru tačaka topografskog detalja;
- 2) kopije snimaka sa označenim položajem tačaka, jedinstvenim oznakama tačaka u okviru projekta i kratkim opisom položaja tačaka;
- 3) opis položaja orijentacionih i kontrolnih tačaka sa fotografijom lokacije;
- 4) originalne zapisnike merenja, odnosno originalne fajlove sa podacima merenja;
- 5) elaborat određivanja koordinata sa ocenom tačnosti;
- 6) spisak koordinata orijentacionih i kontrolnih tačaka.

###### Član 68

<a id="cl68-st1"></a>Izveštaj o određivanju orijentacionih i kontrolnih tačaka sadrži elaborat iz člana 67. ovog pravilnika i preglednu skicu rasporeda realizovanih orijentacionih i kontrolnih tačaka.

<a id="cl68-st2"></a>Pregledna skica iz stava 1. ovog člana izrađuje se na topografskim podlogama istih karakteristika kao podloge korišćene za izradu grafičkog dela plana leta i naročito sadrži:

- 1) granicu područja snimanja;
- 2) realizovane redove snimanja sa oznakama redova;
- 3) položaje projekcionih centara snimaka u okviru svakog reda;
- 4) granicu obuhvata svakog pojedinačnog snimka u razmeri podloge;
- 5) realizovan položaj orijentacionih i kontrolnih tačaka označen odgovarajućim simbolom u zavisnosti od tipa tačke (potpuna, položajna ili visinska);
- 6) jedinstvene oznake svih tačaka.

###### Član 69 – 5.2.15. Aerotriangulacija

<a id="cl69-st1"></a>Aerotriangulacija se vrši posle izvršene kontrole i prijema podataka realizovanog aerofotogrametrijskog snimanja i određivanja orijentacionih i kontrolnih tačaka, a na osnovu izrađenog plana aerotriangulacije.

<a id="cl69-st2"></a>Plan aerotriangulacije izrađuje se na osnovu karakteristika područja (topografske karakteristike, veličina i oblik područja) obuhvaćenog snimanjem, zahtevane tačnosti proizvoda koji se izrađuje na osnovu snimanja, realizovanog aerofotogrametrijskog snimanja i realizovanog rasporeda i broja orijentacionih i kontrolnih tačaka.

<a id="cl69-st3"></a>Plan aerotriangulacije sastoji se iz grafičkog i numeričkog dela.

<a id="cl69-st4"></a>Grafički deo plana aerotriangulacije naročito sadrži:

- 1) granicu područja snimanja;
- 2) položaj projekcionih centara sa oznakama snimaka, odnosno linija snimanja;
- 3) raspored orijentacionih i kontrolnih tačaka sa oznakama;
- 4) podelu na blokove aerotriangulacije sa oznakama.

<a id="cl69-st5"></a>Numerički deo plana aerotriangulacije naročito sadrži:

- 1) zahtevanu tačnost proizvoda koji se izrađuje na osnovu snimanja;
- 2) prethodnu ocenu tačnosti aerotriangulacije;
- 3) spisak koordinata orijentacionih i kontrolnih tačaka sa tačnošću njihovog određivanja;
- 4) spisak inicijalnih vrednosti elemenata spoljašnje orijentacije snimaka sa tačnošću njihovog određivanja;
- 5) vrednosti parametara iz izveštaja o izvršenoj kalibraciji korišćenih uređaja za potrebe realizacije aerofotogrametrijskog snimanja.

###### Član 70 – 5.2.16. Vezne i orijentacione tačke

<a id="cl70-st1"></a>Određivanje broja, rasporeda i slikovnih koordinata veznih tačaka vrši se automatski ili manuelno, odnosno kombinacijom ova dva načina.

###### Član 71

<a id="cl71-st1"></a>Automatsko određivanje veznih tačaka vrši se na osnovu šeme kojom se definiše broj i raspored veznih tačaka i strategije kojom se utvrđuje način njihovog detektovanja u zavisnosti od karakteristika snimljenog područja.

<a id="cl71-st2"></a>Ukoliko su rezultati automatskog određivanja veznih tačaka takvi da ne obezbeđuju pouzdanu vezu u određenim delovima bloka aerotriangulacije, neophodno je izvršiti dopunsko određivanje veznih tačaka.

<a id="cl71-st3"></a>Kod automatskog određivanja veznih tačaka na snimcima prikupljenim površinskim senzorima, minimalni broj veznih tačaka je 12 i one moraju biti ravnomerno raspoređene po periferiji stereomodela.

<a id="cl71-st4"></a>Vezne tačke na snimcima prikupljenim linijskim senzorima moraju biti ravnomerno raspoređene po periferiji snimaka za svaki korišćeni spektralni kanal.

###### Član 72

<a id="cl72-st1"></a>Izbor veznih tačaka pri manuelnom određivanju treba da bude takav da omogućava njihovu nedvosmislenu identifikaciju i pouzdano merenje njihovih slikovnih koordinata na snimcima.

<a id="cl72-st2"></a>Minimalni broj veznih tačaka kod manuelnog određivanja iznosi šest tačaka po stereomodelu, tako da po jedna tačka bude u uglovima stereomodela i po jedna u blizini projekcionih centara snimaka koji čine stereomodel.

###### Član 73

<a id="cl73-st1"></a>Merenje slikovnih koordinata orijentacionih tačaka vrši se manuelno koristeći opise položaja i fotografije lokacija orijentacionih tačaka.

###### Član 74 – 5.2.17. Aerotriangulacija bloka

<a id="cl74-st1"></a>Ulazni podaci u postupku izravnanja jesu:

- 1) slikovne koordinate glavne tačke snimka kod površinskih senzora, odnosno parametri geometrijske korekcije svakog piksela kod linijskih senzora;
- 2) konstanta kamere (žižna daljina);
- 3) rezolucija kamere (veličina piksela digitalne slike);
- 4) terenske kordinate orijentacionih tačaka;
- 5) slikovne koordinate svih veznih i orijentacionih tačaka;
- 6) inicijalne vrednosti koordinata projekcionih centara (E0, N0, h0) i inicijalni elementi prostorne rotacije snimaka (ω, φ, κ) dobijeni pri snimanju površinskim senzorima, odnosno podaci inicijalne trajektorije dobijeni snimanjem linijskim senzorima (podaci GPS/INS sistema);
- 7) dodatni parametri za određivanje i otklanjanje sistematskih grešaka (podaci iz izveštaja o izvršenoj kalibraciji kamere, distorzija filma, uticaj refrakcije, sistematske greške GPS pozicioniranja, greške skeniranja i dr.).

###### Član 75

<a id="cl75-st1"></a>Vrednosti slikovnih koordinata glavne tačke snimka, odnosno parametri geometrijske korekcije svakog piksela, konstanta kamere i rezolucija kamere preuzimaju se iz izveštaja o izvršenoj kalibraciji kamere.

###### Član 76

<a id="cl76-st1"></a>Prilikom korišćenja skeniranog analognog snimka, unutrašnja orijentacija snimka definiše se na osnovu merenja najmanje četiri rubne markice snimka.

<a id="cl76-st2"></a>Podaci o vrednosti konstante kamere, koordinatama rubnih markica i optičkoj distorziji objektiva preuzimaju se iz validnog izveštaja o izvršenoj kalibraciji kamere.

<a id="cl76-st3"></a>Srednje kvadratno odstupanje koordinata rubnih markica ne sme da pređe 30 μm.

###### Član 77

<a id="cl77-st1"></a>Ukoliko se u procesu aerotriangulacije bloka promeni tip orijentacione tačke potrebno je u izveštaju o izvršenoj aerotriangulaciji obrazložiti razlog promene.

###### Član 78

<a id="cl78-st1"></a>Standardna devijacija (rezidual preseka) veznih tačaka u jednom bloku aerotriangulacije mora biti manja od 1/2 piksela.

###### Član 79

<a id="cl79-st1"></a>Apsolutna tačnost aerotriangulacije bloka treba da je takva da srednja kvadratna greška orijentacionih tačaka (mE, mN, mh) bude manja ili jednaka 1/3 zahtevane tačnosti proizvoda, a standardna devijacija jedinice težine σ0 manja ili jednaka 1/2 piksela digitalnog snimka.

###### Član 80 – 5.2.18. Kontrola izvršene aerotriangulacije bloka

<a id="cl80-st1"></a>Kontrola izvršene aerotriangulacije bloka vrši se na osnovu kontrolnih tačaka.

<a id="cl80-st2"></a>Maksimalno dozvoljeno odstupanje na kontrolnim tačkama ne sme da bude veće od tačnosti aerotriangulacije definisane glavnim projektom.

###### Član 81

<a id="cl81-st1"></a>O izvršenoj aerotriangulaciji izrađuje se izveštaj koji naročito sadrži:

- 1) plan aerotriangulacije;
- 2) vrstu i broj korišćenih dodatnih parametara za određivanje i otklanjanje sistematskih grešaka;
- 3) dodatnu dokumentaciju ukoliko se odstupalo od plana aerotriangulacije;
- 4) preglednu skicu rasporeda veznih tačaka sa prikazom granice obuhvata pojedinačnih snimaka;
- 5) statističke podatke o veznim tačkama po modelu kod snimaka prikupljenih površinskim senzorima, odnosno po snimku kada je prikupljanje izvršeno linijskim senzorima;
- 6) spisak konačnih vrednosti elemenata spoljašnje orijentacije snimaka prikupljenih površinskim senzorima, odnosno fajlova trajektorije kod snimaka prikupljenih linijskim senzorima;
- 7) podatke o oceni tačnosti izvršenog izravnanja (σ0 – standardna devijacija jedinice težine, mE, mN i mh orijentacionih tačaka);
- 8) podatke o rezultatima izvršene kontrole aerotriangulacije (spisak vrednosti reziduala kontrolnih tačaka sa analizom).

#### 6. Prikupljanje podataka metodom daljinske detekcije

###### Član 82

<a id="cl82-st1"></a>Prikupljanje podataka metodom daljinske detekcije za potrebe izrade topografsko-kartografskih proizvoda vrši se satelitskim sistemima.

<a id="cl82-st2"></a>U zavisnosti od proizvoda koji se izrađuje na osnovu satelitskih snimaka vrši se izbor satelitskog sistema koji svojim tehničkim karakteristikama može da ispuni zahteve proizvoda.

###### Član 83 – 6.1. Tehnička dokumentacija

<a id="cl83-st1"></a>Projektni zadatak za izradu glavnog projekta topografskog premera metodom daljinske detekcije, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije za izvođenje geodetskih radova, sadrži i:

- 1) opis područja sa topografskim karakteristikama;
- 2) namenu prikupljanja satelitskih snimaka;
- 3) prostornu rezoluciju satelitskih snimaka;
- 4) spektralnu i radiometrijsku rezoluciju satelitskih snimaka;
- 5) karakteristike proizvoda koji se izrađuje na osnovu satelitskih snimaka;
- 6) period i uslove prikupljanja satelitskih snimaka.

###### Član 84

<a id="cl84-st1"></a>Glavni projekat topografskog premera metodom daljinske detekcije, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije za izvođenje geodetskih radova, sadrži i:

- 1) osnovne podatke o satelitskom sistemu za prikupljanje satelitskih snimaka;
- 2) veličinu preklopa satelitskih snimaka;
- 3) plan određivanja orijentacionih i kontrolnih tačaka;
- 4) plan fotosignalizacije;
- 5) kontrole kvaliteta, način njihovog sprovođenja i dozvoljene vrednosti odstupanja za svaku vrstu kontrole po fazama realizacije metode daljinske detekcije;
- 6) standarde;
- 7) način organizacije i format podataka i način imenovanja fajlova.

###### Član 85

<a id="cl85-st1"></a>Tehnički izveštaj o izvršenim radovima iz glavnog projekta naročito sadrži:

- 1) izveštaj o određivanju orijentacionih i kontrolnih tačaka;
- 2) izveštaj o realizaciji pripremnih terenskih radova;
- 3) izveštaj o prikupljanju satelitskih snimaka;
- 4) izveštaj o izvršenim kontrolama kvaliteta prikupljenih satelitskih snimaka;
- 5) izveštaj o izvršenoj aerotriangulaciji.

###### Član 86 – 6.2. Tehnički normativi

<a id="cl86-st1"></a>Izbor satelitskog sistema za prikupljanje satelitskih snimaka vrši se na osnovu sledećih tehničkih karakteristika:

- 1) prostorne rezolucije (rezolucija snimka);
- 2) spektralne rezolucije;
- 3) radiometrijske rezolucije;
- 4) položajne tačnosti;
- 5) vremenske rezolucije.

###### Član 87

<a id="cl87-st1"></a>Prostorna rezolucija satelitskog snimka koji se koristi za izradu proizvoda predstavlja dimenziju piksela satelitskog snimka na terenu.

<a id="cl87-st2"></a>Vrednost prostorne rezolucije iz stava 1. ovog člana mora biti jednaka ili manja od zadate vrednosti prostorne rezolucije proizvoda.

###### Član 88

<a id="cl88-st1"></a>Spektralna rezolucija satelitskog snimka definiše se frekventnim rasponom elektromagnetne energije koju registruje senzor, odnosno širinom intervala i brojem spektralnih kanala.

<a id="cl88-st2"></a>Izbor satelitskog sistema za prikupljanje satelitskih snimaka odgovarajuće spektralne rezolucije (panhromatski, multispektralni i hiperspektralni) vrši se u zavisnosti od informacija koje se dobijaju analizom i interpretacijom spektralnog sadržaja satelitskog snimka.

###### Član 89

<a id="cl89-st1"></a>Radiometrijska rezolucija satelitskog snimka definiše se mogućnošću senzora da detektuje različite nivoe svetlosti.

<a id="cl89-st2"></a>Radiometrijska rezolucija predstavlja broj mogućih vrednosti u svakom opsegu boja označenih brojem bita u koje se može podeliti snimljena energija (npr. na 8-bitnom snimku, vrednosti snimljene energije mogu biti u intervalu od 0 do 255).

<a id="cl89-st3"></a>Radiometrijska rezolucija utiče na kvalitet boja, a samim tim i na mogućnost kvalitetnije interpretacije sadržaja satelitskog snimka.

###### Član 90

<a id="cl90-st1"></a>Položajna tačnost satelitskog snimka predstavlja tačnost pozicioniranja snimka u prostornom referentnom sistemu.

<a id="cl90-st2"></a>Definisanje odnosa između slikovnih koordinata snimka i prostornog referentnog sistema vrši se na osnovu modela za određivanje parametara orijentacije satelitskog snimka (npr. model racionalnih funkcija (RFM), koeficijenti racionalnih polinoma (RPC), model geometrije snimka (IGM) i dr.).

<a id="cl90-st3"></a>Izbor satelitskog sistema za prikupljanje satelitskih snimaka odgovarajuće položajne tačnosti vrši se u zavisnosti od zahtevane položajne tačnosti proizvoda.

<a id="cl90-st4"></a>Ako položajna tačnost satelitskog snimka definisana modelom ne zadovoljava zahtevanu položajnu tačnost proizvoda izvršiće se apsolutna orijentacija korišćenjem orijentacionih tačaka.

###### Član 91

<a id="cl91-st1"></a>Vremenska rezolucija satelitskog sistema predstavlja vremenski interval između dva uzastopna snimanja istog područja.

<a id="cl91-st2"></a>Izbor satelitskog sistema odgovarajuće vremenske rezolucije vrši se u zavisnosti od zadatog perioda prikupljanja satelitskih snimaka za potrebe izrade proizvoda.

###### Član 92

<a id="cl92-st1"></a>Izveštaj o prikupljanju satelitskih snimaka naročito sadrži:

- 1) opšte informacije o području snimanja;
- 2) tehničke karakteristike satelitskog sistema;
- 3) spisak isporučenih podataka (snimci, meta fajlovi i parametri orijentacije);
- 4) dokument kojim se uređuje način korišćenja isporučenih podataka;
- 5) podatke o distributeru.

###### Član 93

<a id="cl93-st1"></a>Plan određivanja orijentacionih i kontrolnih tačaka, plan fotosignalizacije i pripremni terenski radovi, određivanje orijentacionih i kontrolnih tačaka, kontrola kvaliteta prikupljenih satelitskih snimaka i aerotriangulacija kod metode daljinske detekcije vrše se u skladu sa tehničkim normativima aerofotogrametrijske metode.

<a id="cl93-st2"></a>Izveštaj o svakoj fazi iz stava 1. ovog člana izrađuje se u skladu sa odredbama ovog pravilnika koje se odnose na izradu izveštaja u postupku snimanja aerofotogrametrijskom metodom.

<a id="cl93-st3"></a>Izveštaji iz stava 2. ovog člana sastavni su deo tehničkog izveštaja o izvršenim radovima iz glavnog projekta.

###### Član 94

<a id="cl94-st1"></a>Za svaki skup satelitskih snimaka koji imaju identične karakteristike, izrađuje se fajl koji sadrži metapodatke.

#### 7. Prikupljanje podataka LiDAR metodom

###### Član 95

<a id="cl95-st1"></a>LiDAR metoda premera predstavlja postupak kojim se, na osnovu laserskog skeniranja iz vazduha i podataka koji se prikupljaju korišćenjem dodatnih uređaja ugrađenih u LiDAR sistem, dobijaju koordinate za svaku tačku površi od koje se odbio laserski zrak (teren, prirodni i izgrađeni objekti).

###### Član 96 – 7.1. Tehnička dokumentacija

<a id="cl96-st1"></a>Projektni zadatak za izradu glavnog projekta topografskog premera LiDAR metodom, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije za izvođenje geodetskih radova, sadrži i:

- 1) opis područja sa topografskim karakteristikama;
- 2) namenu prikupljanja podataka;
- 3) specifikaciju proizvoda koji se izrađuje na osnovu laserskog skeniranja (format, gustina tačaka, očekivana apsolutna tačnost, prostorni referentni sistem i dr.);
- 4) period i uslove laserskog skeniranja.

###### Član 97

<a id="cl97-st1"></a>Za potrebe izrade glavnog projekta topografskog premera LiDAR metodom vrše se prethodni radovi koji obuhvataju prikupljanje geodetskih podloga (topografske karte, ortofoto, digitalni model terena) za područje koje je predmet snimanja, podataka o platformi (letelici) i senzoru kojim se obavlja skeniranje, tačkama GNSS mreže, karakteristikama terena (vlažnost zemljišta, topografija terena, vegetacija) i dr.

###### Član 98

<a id="cl98-st1"></a>Glavni projekat topografskog premera LiDAR metodom, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije za izvođenje geodetskih radova, sadrži i:

- 1) vrstu LiDAR senzora sa navedenim osnovnim karakteristikama;
- 2) tip GPS/INS sistema;
- 3) tip platforme;
- 4) gustinu oblaka tačaka;
- 5) veličinu preklopa linija laserskog skeniranja;
- 6) plan leta;
- 7) plan određivanja kontrolnih tačaka;
- 8) prethodnu ocenu tačnosti prikupljenih podataka;
- 9) kontrole kvaliteta, način njihovog sprovođenja i dozvoljene vrednosti odstupanja za svaku vrstu kontrole po fazama realizacije LiDAR metode;
- 10) standarde;
- 11) način organizacije i format podataka i način imenovanja fajlova.

###### Član 99

<a id="cl99-st1"></a>Ukoliko je projektnim zadatkom definisano da se pored laserskog skeniranja LiDAR metodom vrši i snimanje aerofotogrametrijskom metodom, za potrebe projektovanja i realizacije snimanja, pored tehničkih normativa za LiDAR metodu, primenjuju se i tehnički normativi za aerofotogrametrijsku metodu premera propisani ovim pravilnikom.

###### Član 100

<a id="cl100-st1"></a>Tehnički izveštaj o izvršenim radovima iz glavnog projekta naročito sadrži:

- 1) izveštaj o izvršenoj kalibraciji GPS/INS sistema;
- 2) izveštaj o izvršenoj kalibraciji LiDAR senzora;
- 3) izveštaj o izvršenim pripremnim radovima;
- 4) izveštaj o realizaciji laserskog skeniranja iz vazduha;
- 5) izveštaj o preliminarnoj kontroli podataka GPS/INS sistema i podataka laserskog skeniranja;
- 6) izveštaj o obradi prikupljenih podataka;
- 7) izveštaj o izvršenim kontrolama kvaliteta realizovanog laserskog skeniranja.

###### Član 101 – 7.2. Tehnički normativi

<a id="cl101-st1"></a>Za LiDAR sistem (LiDAR senzor i GPS/INS sistem) moraju da postoje izveštaji o izvršenoj kalibraciji LiDAR senzora i GPS/INS sistema (boresight i lever arm kalibracija) koji ne smeju biti stariji od šest meseci i koji su sastavni deo tehničkog izveštaja o izvršenim radovima iz glavnog projekta.

<a id="cl101-st2"></a>Izveštaj o izvršenoj kalibraciji GPS/INS sistema može se izraditi i na osnovu testiranja sistema na test-poligonu neposredno pre početka snimanja.

<a id="cl101-st3"></a>Zahtevana tačnost elemenata GPS/INS sistema data je u članu 14. ovog pravilnika – Tabela 1.

###### Član 102

<a id="cl102-st1"></a>Za realizaciju laserskog skeniranja koriste se platforme sa sposobnošću stabilnog leta na propisanim visinama.

###### Član 103

<a id="cl103-st1"></a>Lasersko skeniranje izvodi se, po pravilu, sa poprečnim preklopom linija skeniranja od 30%.

<a id="cl103-st2"></a>U zavisnosti od topografskih karakteristika terena i vrste proizvoda, veličina poprečnog preklopa linija skeniranja može biti i veća od 30%.

<a id="cl103-st3"></a>Odstupanje realizovanog poprečnog preklopa linija skeniranja ne sme biti veće od trećine projektovanog poprečnog preklopa.

###### Član 104

<a id="cl104-st1"></a>Za potrebe izrade digitalnih visinskih modela lasersko skeniranje vrši se u periodu najmanje vegetacije (rano proleće ili kasna jesen).

<a id="cl104-st2"></a>Atmosferski uslovi u toku laserskog skeniranja treba da budu stabilni, bez padavina, jakog vetra, oblačnosti, magle, isparenja i sličnih pojava koje utiču na kvalitet laserskog skeniranja.

<a id="cl104-st3"></a>Lasersko skeniranje ne treba vršiti posle padavina i u periodu izraženih površinskih voda.

<a id="cl104-st4"></a>U zavisnosti od namene laserskog skeniranja, odnosno specifikacije pojedinih proizvoda, projektnim zadatkom mogu se definisati i drugačiji uslovi i period za realizaciju laserskog skeniranja.

###### Član 105 – 7.2.1. Plan leta

<a id="cl105-st1"></a>Izrada plana leta obuhvata definisanje linija skeniranja u državnom referentnom sistemu i pratećih parametara laserskog skeniranja.

<a id="cl105-st2"></a>Plan leta sastoji se iz numeričkog i grafičkog dela, koji mogu biti u analognom ili digitalnom obliku.

###### Član 106

<a id="cl106-st1"></a>Numerički deo plana leta obuhvata računanje elemenata datih u Tabeli 3.

<a id="cl106-st2"></a>Tabela 3.

<a id="cl106-st3"></a>Za računanje elemenata plana leta iz Tabele 3. koriste se sledeći parametri:

<a id="cl106-st4"></a>dx – rastojanje između tačaka u pravcu linije leta;

<a id="cl106-st5"></a>dy – rastojanje između tačaka u pravcu upravnom na liniju leta;

<a id="cl106-st6"></a>fs – frekvencija skeniranja;

<a id="cl106-st7"></a>fp – frekvencija skenera;

<a id="cl106-st8"></a>θ – ugao skeniranja;

<a id="cl106-st9"></a>w – veličina područja zahvaćenog skeniranjem;

<a id="cl106-st10"></a>ht – nadmorska visina terena.

<a id="cl106-st11"></a>Parametri iz stava 2. ovog člana definišu se u skladu sa zahtevima iz projektnog zadatka.

###### Član 107

<a id="cl107-st1"></a>Grafički deo plana leta izrađuje se na odgovarajućim geodetskim podlogama i naročito sadrži:

- 1) granicu područja skeniranja;
- 2) linije skeniranja;
- 3) oznake linija skeniranja;
- 4) apsolutnu visinu leta za svaki red.

###### Član 108

<a id="cl108-st1"></a>Plan leta izrađuje se tako da područje skeniranja bude u potpunosti obuhvaćeno, bez obzira na njegove topografske karakteristike.

<a id="cl108-st2"></a>Linija skeniranja se planira tako da se snimanje izvrši na istoj apsolutnoj visini u odnosu na referentnu površ.

<a id="cl108-st3"></a>Apsolutna visina leta definiše se u odnosu na srednju vrednost visina na području obuhvaćenom redom snimanja.

<a id="cl108-st4"></a>Prelet letelice za inicijalizaciju IMU jedinice radi eliminisanja kumulativne greške, vrši se u vremenskim intervalima koji se određuju glavnim projektom i zavise od specifikacije korišćenog sistema.

###### Član 109

<a id="cl109-st1"></a>Za izvođenje laserskog skeniranja koristi se mreža permanentnih GNSS stanica nacionalne referentne mreže (AGROS).

<a id="cl109-st2"></a>Rastojanje između letelice i permanentne GNSS stanice u svakoj tački skeniranja (računajući i okret letelice) ne sme biti veće od 30 km.

<a id="cl109-st3"></a>Za izvođenje laserskog skeniranja koriste se najmanje dve permanentne GNSS stanice.

<a id="cl109-st4"></a>Ukoliko se postojeće permanentne GNSS stanice ne nalaze na propisanom rastojanju od letelice i u propisanom broju, postavljaju se privremene GNSS stanice.

<a id="cl109-st5"></a>Pozicija privremene GNSS stanice određuje se tako da se obezbedi kvalitetan prijem signala GNSS satelita.

<a id="cl109-st6"></a>Nagib letelice pri okretu za skeniranje sledećeg reda ne sme biti veći od 20°.

###### Član 110 – 7.2.2. Pripremni radovi

<a id="cl110-st1"></a>Pripremni radovi koji se obavljaju pre početka laserskog skeniranja izvode se u skladu sa utvrđenim planom određivanja kontrolnih tačaka i obuhvataju prikupljanje podataka neophodnih za definisanje položaja kontrolnih tačaka, pripremu terena i određivanje kontrolnih tačaka.

###### Član 111

<a id="cl111-st1"></a>Za potrebe kontrole apsolutne visinske tačnosti podataka prikupljenih LiDAR metodom na terenu se meri grid (mreža) kontrolnih tačaka na definisanim lokacijama u okviru područja skeniranja.

###### Član 112

<a id="cl112-st1"></a>Plan određivanja kontrolnih tačaka obuhvata:

- 1) definisanje broja i rasporeda gridova kontrolnih tačaka u okviru područja skeniranja;
- 2) definisanje dimenzija gridova i rastojanje tačaka u gridovima;
- 3) definisanje tačnosti, metode i načina određivanja koordinata kontrolnih tačaka;
- 4) izradu pregledne skice rasporeda gridova kontrolnih tačaka.

<a id="cl112-st2"></a>U izuzetnim slučajevima može se definisati skup kontrolnih tačaka duž linijskih objekata od stabilnog materijala (asfaltni put, pruga i sl.).

###### Član 113

<a id="cl113-st1"></a>Broj i raspored gridova kontrolnih tačaka zavisi od karakteristika područja obuhvaćenog skeniranjem i karakteristika proizvoda koji se izrađuje na osnovu skeniranja.

<a id="cl113-st2"></a>Gridovi kontrolnih tačaka moraju biti ravnomerno raspoređeni na području skeniranja i ne smeju biti u blizini visokih objekata.

<a id="cl113-st3"></a>Ukoliko se na području skeniranja nalazi oblast sa posebnim topografskim karakteristikama postavlja se dodatni broj gridova kontrolnih tačaka u toj oblasti ili njenoj neposrednoj blizini.

<a id="cl113-st4"></a>Radi efektivnije kontrole prikupljenih podataka, lokacije gridova kontrolnih tačaka biraju se tako da budu na području preklopa skeniranja ukoliko fizičke karakteristike područja to dozvoljavaju.

###### Član 114

<a id="cl114-st1"></a>Teren na kome se nalaze tačke kontrolnog grida mora biti od čvrstog materijala (beton, asfalt i sl.) sa ravnomernim nagibom manjim od 20°.

<a id="cl114-st2"></a>Krajnje tačke grida moraju biti udaljene najmanje 0,5 m od ivica površina čije karakteristike utiču na kvalitet prikupljanja podataka (travnate, vodene i druge površine) i od mesta gde teren naglo menja pad.

<a id="cl114-st3"></a>Broj tačaka u gridu kontrolnih tačaka ne sme biti manji od 25.

###### Član 115

<a id="cl115-st1"></a>Pregledna skica rasporeda gridova kontrolnih tačaka izrađuje se na odgovarajućim geodetskim podlogama i naročito sadrži:

- 1) granicu područja skeniranja;
- 2) linije skeniranja sa oznakama linija;
- 3) planiran položaj gridova kontrolnih tačaka;
- 4) jedinstvene oznake svih lokacija gridova kontrolnih tačaka.

###### Član 116

<a id="cl116-st1"></a>Tačke kontrolnog grida određuju se neposredno pre skeniranja.

<a id="cl116-st2"></a>Određivanje tačaka kontrolnog grida može se vršiti i neposredno posle skeniranja radi otklanjanja eventualnih odstupanja utvrđenih prilikom kontrole relativne tačnosti prikupljenih podataka.

<a id="cl116-st3"></a>Koordinate kontrolnih tačaka grida moraju biti određene sa najmanje trostruko većom tačnošću od položajne i visinske tačnosti podataka prikupljenih LiDAR metodom.

###### Član 117

<a id="cl117-st1"></a>Posle završenih pripremnih radova izrađuje se izveštaj o izvršenim pripremnim radovima, koji naročito sadrži:

- 1) osnovne informacije o vrsti, obimu i načinu realizacije pripremnih radova;
- 2) elaborat o izvršenom određivanju kontrolnih tačaka grida sa spiskom koordinata i ocenom tačnosti;
- 3) preglednu skicu realizovanog rasporeda gridova kontrolnih tačaka.

###### Član 118 – 7.2.3. Realizacija laserskog skeniranja

<a id="cl118-st1"></a>Neposredno pre početka laserskog skeniranja vrši se provera opreme, sistema za globalno pozicioniranje i vremenskih uslova o čemu se izrađuje izveštaj.

###### Član 119

<a id="cl119-st1"></a>O realizaciji laserskog skeniranja izrađuje se izveštaj koji naročito sadrži:

- 1) osnovne informacije o području skeniranja i korišćenoj opremi;
- 2) oznake linija skeniranja;
- 3) vreme početka i završetka skeniranja za svaku liniju;
- 4) informacije o kvalitetu GPS podataka (GDOP, broj satelita).

###### Član 120

<a id="cl120-st1"></a>Ukoliko u toku laserskog skeniranja dođe do pojava koje onemogućavaju njegovu adekvatnu realizaciju na većem delu ili u potpunosti, skeniranje se prekida uz navođenje razloga za njegovo prekidanje u izveštaju iz člana 119. ovog pravilnika.

###### Član 121

<a id="cl121-st1"></a>Neposredno posle realizacije laserskog skeniranja vrši se preliminarna kontrola podataka GPS/INS sistema i podataka prikupljenih laserskim skeniranjem.

<a id="cl121-st2"></a>Preliminarna kontrola podataka GPS/INS sistema obuhvata:

- 1) kontrolu intervala prikupljanja podataka;
- 2) proveru postojanja prekida u prikupljanju podataka;
- 3) kontrolu pokrivenosti područja od interesa podacima;
- 4) proveru da Rinex fajl sadrži podatak o visini antene;
- 5) proveru da Rinex fajl sadrži zvanične koordinate permanentne GNSS stanice;
- 6) proveru minimalnog broja satelita pri laserskom skeniranju i vrednost GDOP.

<a id="cl121-st3"></a>Preliminarna kontrola podataka prikupljenih laserskim skeniranjem obuhvata:

- 1) proveru pokrivenosti područja podacima;
- 2) proveru kompletnosti i ispravnosti prikupljenih podataka;
- 3) proveru gustine prikupljenog oblaka tačaka.

###### Član 122

<a id="cl122-st1"></a>Posle realizovanog laserskog skeniranja izrađuje se grafički deo realizovanog plana leta koji naročito sadrži:

- 1) granicu područja skeniranja;
- 2) linije skeniranja sa oznakama i realizovanim pravcima leta;
- 3) realizovanu apsolutnu visinu leta za svaku liniju skeniranja.

<a id="cl122-st2"></a>Grafički deo realizovanog plana leta izrađuje se na geodetskim podlogama koje imaju iste karakteristike kao i geodetske podloge korišćene za izradu grafičkog dela plana leta.

###### Član 123

<a id="cl123-st1"></a>Ako se preliminarnom kontrolom podataka realizovanog laserskog skeniranja utvrde propusti, greške ili nedostaci, isti se moraju otkloniti ponovnim skeniranjem.

<a id="cl123-st2"></a>O izvršenoj preliminarnoj kontroli podataka GPS/INS sistema i podataka laserskog skeniranja izrađuje se izveštaj koji sadrži i grafički deo realizovanog plana leta iz člana 122. ovog pravilnika.

###### Član 124 – 7.2.4. Obrada prikupljenih podataka i izrada oblaka tačaka

<a id="cl124-st1"></a>Posle obavljene preliminarne kontrole podataka GPS/INS sistema računa se optimalna trajektorija laserskog skeniranja.

<a id="cl124-st2"></a>Za potrebe kontrole pouzdanosti izračunate trajektorije vrši se nezavisno računanje trajektorije korišćenjem podataka druge permanentne GNSS stanice na odabranom delu područja obuhvaćenog laserskim skeniranjem.

<a id="cl124-st3"></a>Posle određivanja optimalne trajektorije laserskog skeniranja izrađuje se izveštaj o računanju optimalne trajektorije koji predstavlja sastavni deo izveštaja o obradi prikupljenih podataka.

###### Član 125

<a id="cl125-st1"></a>Na osnovu izračunate optimalne trajektorije laserskog skeniranja i drugih neophodnih podataka (nagib laserskog zraka, vrednosti odstojanja za svaku tačku i dr.) formira se oblak prikupljenih tačaka za svaku liniju skeniranja.

###### Član 126

<a id="cl126-st1"></a>Podaci koji su prikupljeni na području preklopa linija skeniranja koriste se za relativno izravnanje prikupljenih podataka radi otklanjanja sistematskih grešaka LiDAR sistema.

###### Član 127

<a id="cl127-st1"></a>Ako se u postupku obrade podataka prikupljenih LiDAR metodom utvrdi da nije postignuta zadata visinska tačnost proizvoda, koristi se grid tačaka veće tačnosti za ponovnu obradu podataka.

###### Član 128

<a id="cl128-st1"></a>Format prikupljenog i obrađenog oblaka tačaka je LAS format.

<a id="cl128-st2"></a>Za svaki skup podataka iz stava 1. ovog člana, koji imaju identične karakteristike, izrađuje se fajl koji sadrži metapodatke.

###### Član 129

<a id="cl129-st1"></a>O obradi prikupljenih podataka laserskog skeniranja izrađuje se izveštaj.

###### Član 130 – 7.3. Kontrola kvaliteta realizovanog laserskog skeniranja

<a id="cl130-st1"></a>Kontrola kvaliteta realizovanog laserskog skeniranja obuhvata:

- 1) kontrolu parametara realizovanog laserskog skeniranja;
- 2) kontrolu podataka GPS/INS sistema;
- 3) kontrolu prikupljenih podataka (oblak tačaka).

<a id="cl130-st2"></a>O izvršenim kontrolama iz stava 1. ovog člana izrađuju se izveštaji koji naročito sadrže:

- 1) predmet kontrole;
- 2) obim kontrole (veličina uzorka ili kompletno);
- 3) način sprovođenja kontrole;
- 4) činjenice utvrđene prilikom kontrole;
- 5) ispunjenost kriterijuma prihvatljivosti;
- 6) mere za otklanjanje nedostataka;
- 7) datum kontrole;
- 8) podatke o licu koje je izvršilo kontrolu.

###### Član 131

<a id="cl131-st1"></a>Kontrola parametara realizovanog laserskog skeniranja naročito obuhvata:

- 1) kontrolu uslova realizovanog laserskog skeniranja (atmosferski uslovi, stanje terena, i dr.);
- 2) kontrolu izveštaja o izvršenoj kalibraciji korišćenog LiDAR senzora;
- 3) kontrolu realizovanih linija skeniranja;
- 4) kontrolu realizovane visine leta;
- 5) kontrolu realizovanog poprečnog preklopa skeniranja.

###### Član 132

<a id="cl132-st1"></a>Kontrola podataka GPS/INS sistema naročito obuhvata:

- 1) kontrolu uslova prilikom prikupljanja podataka (vrsta opreme, prijem signala u letelici i na GNSS permanentnoj stanici, konstelacija satelita i dr.);
- 2) kontrolu izveštaja o izvršenoj kalibraciji korišćenog GPS/INS sistema;
- 3) kontrolu kompletnosti i tačnosti podataka GPS/INS sistema;
- 4) kontrolu procesa određivanja i kvaliteta optimalne trajektorije.

###### Član 133

<a id="cl133-st1"></a>Kontrola kvaliteta prikupljenih podataka naročito obuhvata:

- 1) kontrolu pokrivenosti područja skeniranja;
- 2) kontrolu kompletnosti podataka skeniranja;
- 3) kontrolu gustine prikupljenog oblaka tačaka;
- 4) kontrolu relativne visinske tačnosti prikupljenog oblaka tačaka;
- 5) kontrolu apsolutne visinske tačnosti prikupljenog oblaka tačaka.

###### Član 134

<a id="cl134-st1"></a>Gustina prikupljenog oblaka tačaka izražava se brojem tačaka po kvadratnom metru.

<a id="cl134-st2"></a>Srednja gustina prikupljenog oblaka tačaka računa se na osnovu tačaka prvog povratnog signala iz centralnih delova područja zahvaćenih skeniranjem za svaku liniju skeniranja.

<a id="cl134-st3"></a>Srednja gustina prikupljenog oblaka tačaka mora da bude u skladu sa vrednostima definisanim glavnim projektom.

<a id="cl134-st4"></a>Srednje rastojanje tačaka u pravcu linije leta (dx) i srednje rastojanje tačaka u pravcu upravnom na liniju leta (dy) treba da budu približno jednaki.

###### Član 135

<a id="cl135-st1"></a>Kontrola relativne visinske tačnosti prikupljenog oblaka tačaka vrši se upoređenjem visina tačaka iz dve linije skeniranja na području preklopa skeniranja.

<a id="cl135-st2"></a>Izbor lokacija za kontrolu relativne visinske tačnosti mora biti na terenu od čvrstog materijala (beton, asfalt i sl.) sa ravnomernim nagibom manjim od 20°.

<a id="cl135-st3"></a>Srednja kvadratna greška odstupanja visina mora biti manja ili jednaka vrednosti definisanoj glavnim projektom.

###### Član 136

<a id="cl136-st1"></a>Kontrola apsolutne visinske tačnosti obrađenog oblaka tačaka vrši se upoređenjem interpolovanih visina iz obrađenog oblaka tačaka i visina grida kontrolnih tačaka.

<a id="cl136-st2"></a>Srednja kvadratna greška odstupanja visina obrađenog oblaka tačaka ne sme biti veća od vrednosti definisane projektnim zadatkom.

### III. TOPOGRAFSKO-KARTOGRAFSKA BAZA PODATAKA

###### Član 137

<a id="cl137-st1"></a>Topografsko-kartografska baza podataka formira se za teritoriju Republike Srbije iz podataka topografskog premera i drugih izvora i namenjena je za izradu topografsko-kartografskih proizvoda.

<a id="cl137-st2"></a>Topografsko-kartografska baza podataka naročito sadrži:

- 1) digitalni model terena;
- 2) digitalni ortofoto;
- 3) osnovni topografski model.

<a id="cl137-st3"></a>Topografsko-kartografsku bazu podataka formira i održava Zavod.

<a id="cl137-st4"></a>Topografsko-kartografska baza podataka jeste podsistem geodetsko-katastarskog informacionog sistema, koji se u informatičkom smislu izrađuje i održava u skladu sa podzakonskim aktom kojim se uređuje geodetsko-katastarski informacioni sistem.

###### Član 138

<a id="cl138-st1"></a>Za potrebe ažuriranja topografsko-kartografske baze podataka vrši se periodično snimanje teritorije Republike Srbije iz vazduha i prikupljanje podataka drugim metodama i postupcima.

<a id="cl138-st2"></a>Periodično aerofotogrametrijsko snimanje vrši se tako da dimenzija slikovnog elementa (piksela) aerofotogrametrijskog snimka na terenu ne bude veća od 40 cm.

#### 1. Digitalni visinski model

###### Član 139

<a id="cl139-st1"></a>Digitalni visinski model, koji se odnosi na fizičku površ zemlje (teren) i koji se izrađuje za celokupnu teritoriju Republike Srbije, naziva se Digitalni model terena Republike Srbije i označava se sa SRB_DMT.

<a id="cl139-st2"></a>SRB_DMT obavezan je sadržaj topografsko-kartografske baze podataka iz člana 137. stav 2. ovog pravilnika.

<a id="cl139-st3"></a>Standardni format podataka SRB_DMT-a je ASCII (.xyz) format za tačke i ESRI Shapefile (.shp) format za strukturne linije.

<a id="cl139-st4"></a>Podaci SRB_DMT mogu se koristiti za izradu topografsko-kartografskih proizvoda.

<a id="cl139-st5"></a>Sadržaj SRB_DMT prilagođava se karakteristikama proizvoda za čiju se izradu koristi.

###### Član 140 – 1.1. Tehnička dokumentacija

<a id="cl140-st1"></a>Projektni zadatak za izradu glavnog projekta izrade DVM-a, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije, sadrži i:

- 1) opis područja sa topografskim karakteristikama;
- 2) namenu DVM-a;
- 3) opis izvora podataka za izradu DVM-a;
- 4) opis strukture i formata podataka DVM-a;
- 5) srednju kvadratnu grešku visina DVM-a;
- 6) prostorni referentni sistem u kome će se georeferencirati podaci DVM-a;
- 7) način formiranja podataka DVM-a.

###### Član 141

<a id="cl141-st1"></a>Glavni projekat izrade DVM-a, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije, sadrži i:

- 1) način prikupljanja podataka za potrebe izrade DVM-a sa prethodnom ocenom tačnosti;
- 2) način izrade DVM-a sa prethodnom ocenom tačnosti;
- 3) kontrole kvaliteta, način njihovog sprovođenja i kriterijume prihvatljivosti za svaku vrstu kontrole po fazama izrade DVM-a;
- 4) način formiranja pojedinačnih fajlova DVM-a sa preglednom skicom;
- 5) način organizacije i format podataka DVM-a.

###### Član 142

<a id="cl142-st1"></a>Tehnički izveštaj o izvršenim radovima iz glavnog projekta naročito sadrži:

- 1) detaljne opise podataka, primenjenih metoda i postupaka u izradi DVM-a prema fazama predviđenim glavnim projektom;
- 2) preglednu skicu sa prikazom granice područja, granicama oblasti za koje su generisani podaci DVM-a i oznakama tih oblasti;
- 3) podatke o softverima koji su korišćeni za izradu DVM-a (naziv, verzija, proizvođač, broj licence i dr.);
- 4) izveštaj o izvršenim kontrolama kvaliteta u svim fazama izrade DVM-a;
- 5) spisak fajlova formiranog DVM-a koji sadrži: redni broj, oznaku fajla, ime i format fajla, vrstu i oznaku medija na kome se nalaze podaci DVM-a;
- 6) preglednu skicu sa prikazom granice zadatka, granicama područja za koja su formirani pojedinačni fajlovi DVM-a i oznakama tih fajlova.

###### Član 143 – 1.2. Tehnički normativi

<a id="cl143-st1"></a>Osnovni kvalitativni parametri koji definišu DVM jesu: srednja kvadratna greška visina (mh) i struktura podataka DVM-a.

###### Član 144

<a id="cl144-st1"></a>Izrada DVM-a obuhvata sledeće faze:

- 1) prikupljanje podataka;
- 2) generisanje i korekcija podataka DVM-a;
- 3) formiranje pojedinačnih fajlova DVM-a.

###### Član 145 – 1.2.1. Prikupljanje podataka

<a id="cl145-st1"></a>Prikupljanje podataka aerofotogrametrijskom, odnosno LiDAR metodom za potrebe izrade DVM-a vrši se u skladu sa odredbama čl. 7. do 81, odnosno čl. 95. do 136. ovog pravilnika.

###### Član 146 – 1.2.2. Generisanje i korekcija podataka DVM-a

<a id="cl146-st1"></a>Generisanje podataka DVM-a podrazumeva određivanje njihovog položaja i visine u državnom referentnom sistemu.

<a id="cl146-st2"></a>Podaci DVM-a mogu biti: mreža tačaka, strukturne linije i karakteristične tačke u zavisnosti od namene DVM-a.

<a id="cl146-st3"></a>Stepen aproksimacije DVM-a mora biti u skladu sa zahtevanom tačnošću DVM-a i konfiguracijom površi čiji se visinski model izrađuje.

<a id="cl146-st4"></a>Ukoliko se DVM generiše samo na osnovu mreže tačaka ili samo na osnovu strukturnih linija, gustina njihovog rasporeda zavisi od zahtevane tačnosti DVM-a i konfiguracije površi čiji se visinski model izrađuje (veće visinske razlike zahtevaju gušći raspored i obrnuto).

<a id="cl146-st5"></a>Ukoliko se DVM generiše na osnovu mreže tačaka u kombinaciji sa strukturnim linijama, gustina tačaka može biti manja od gustine tačaka iz stava 4. ovog člana.

<a id="cl146-st6"></a>Ako se podaci DVM-a generišu automatski, neophodno je izvršiti kontrolu podataka i eventualnu korekciju.

<a id="cl146-st7"></a>Ukoliko se generisanje podataka DVM-a vrši po oblastima (delovima područja), posle objedinjavanja podataka DVM-a neophodno je izvršiti kontrolu usaglašenosti podataka na spojevima i eventualnu korekciju.

<a id="cl146-st8"></a>Za područje generisanja podataka DVM-a izrađuje se pregledna skica koja naročito sadrži:

- 1) granicu područja;
- 2) granice oblasti za koje su generisani podaci DVM-a;
- 3) oznake oblasti generisanja podataka DVM-a.

###### Član 147 – 1.2.3. Formiranje pojedinačnih fajlova DVM-a

<a id="cl147-st1"></a>Parametri georeferenciranja podataka DVM-a, format podataka, područje za koje se formiraju pojedinačni fajlovi DVM-a i njihove oznake definišu se projektnim zadatkom.

<a id="cl147-st2"></a>Formiranje pojedinačnih fajlova DVM-a vrši se u zavisnosti od strukture podataka i u skladu sa odredbama podzakonskog akta kojim je uređena podela na listove karata i planova u državnoj projekciji.

<a id="cl147-st3"></a>Fajlovi iz stava 2. ovog člana označavaju se u skladu sa oznakama listova odgovarajuće razmere.

<a id="cl147-st4"></a>Za skup pojedinačnih fajlova DVM-a za određeno područje, koji imaju identične karakteristike, izrađuje se fajl koji sadrži metapodatke o DVM-u tog područja.

<a id="cl147-st5"></a>Za područje izrade DVM-a izrađuje se pregledna skica koja naročito sadrži:

- 1) granicu područja;
- 2) granice područja pojedinačnih DVM-ova;
- 3) oznake pojedinačnih fajlova DVM-a.

###### Član 148 – 1.3. Kontrola kvaliteta DVM-a

<a id="cl148-st1"></a>Kontrola kvaliteta DVM-a obavlja se u svim fazama izrade DVM-a i obuhvata:

- 1) kontrolu prikupljanja podataka;
- 2) kontrolu generisanja i korekcije podataka;
- 3) kontrolu formiranja pojedinačnih fajlova.

<a id="cl148-st2"></a>O izvršenim kontrolama iz stava 1. ovog člana izrađuju se izveštaji koji naročito sadrže:

- 1) predmet kontrole;
- 2) obim kontrole (veličina uzorka ili kompletno);
- 3) način sprovođenja kontrole;
- 4) činjenice utvrđene prilikom kontrole;
- 5) ispunjenost kriterijuma prihvatljivosti;
- 6) mere za otklanjanje nedostataka;
- 7) priloge;
- 8) datum kontrole;
- 9) podatke o licu koje je izvršilo kontrolu.

###### Član 149

<a id="cl149-st1"></a>Kontrola generisanja i korekcije podataka DVM-a naročito obuhvata:

- 1) kontrolu podataka o korišćenom softveru (funkcionalnost, licenca i dr.);
- 2) kontrolu metode i načina generisanja podataka DVM-a, kao i primene tehničkih normativa;
- 3) kontrolu izvršene transformacije podataka ukoliko se generisanje podataka vrši u nekom drugom prostornom referentnom sistemu u odnosu na referentni sistem izrađenog DVM-a;
- 4) kontrolu pokrivenosti područja podacima;
- 5) kontrolu strukture podataka DVM-a (tip, raspored, gustina i dr.);
- 6) kontrolu kompletnosti podataka;
- 7) kontrolu podataka DVM-a na spojevima oblasti generisanja (odstupanja u vertikalnom i horizontalnom smislu, rascepi i dr.);
- 8) kontrolu grubih grešaka DVM-a;
- 9) kontrolu porekla, tačnosti i pouzdanosti podataka (kontrolnih tačaka ili kontrolnog DVM-a) korišćenih u postupku ocene tačnosti DVM-a;
- 10) kontrolu visinske tačnosti DVM-a (relativna i/ili apsolutna tačnost).

<a id="cl149-st2"></a>Izveštaj o izvršenoj kontroli kvaliteta iz stava 1. ovog člana sadrži i:

- 1) preglednu skicu rasporeda oblasti nad kojima se vrši kontrola tačnosti DVM-a i spisak koordinata kontrolnih tačaka;
- 2) tabelarni prikaz analize kontrolnih merenja.

###### Član 150

<a id="cl150-st1"></a>Prilikom izbora oblasti nad kojima se vrši kontrola apsolutne visinske tačnosti DVM-a potrebno je pridržavati se sledećih pravila:

- 1) oblasti treba da budu pravilnog oblika i ravnomerno raspoređene u okviru područja izrade DVM-a;
- 2) oblasti treba da imaju različite topografske karakteristike (različita konfiguracija terena, različit zemljišni pokrivač i dr.).

<a id="cl150-st2"></a>Ukupna površina oblasti nad kojima se vrši kontrola apsolutne visinske tačnosti DVM-a ne može biti manja od 5% od ukupne površine područja za koje je DVM izrađen.

<a id="cl150-st3"></a>Kontrolne tačke koje se koriste za kontrolu apsolutne visinske tačnosti DVM-a biraju se na ravnom terenu ili terenu ujednačenog nagiba i moraju biti ravnomerno raspoređene u okviru izabrane oblasti.

<a id="cl150-st4"></a>Broj i raspored kontrolnih tačaka određuje se u zavisnosti od veličine izabrane oblasti, tako da rastojanje između kontrolnih tačaka bude približno 1/10 veličine dijagonale te oblasti.

<a id="cl150-st5"></a>Kontrolne tačke moraju biti određene iz nezavisnog izvora sa najmanje tri puta većom tačnošću od zadate tačnosti DVM-a.

###### Član 151

<a id="cl151-st1"></a>Kontrola relativne visinske tačnosti DVM-a vrši se izborom kontrolnih tačaka u okviru izabrane oblasti tako da budu raspoređene i locirane pri vrhu i u dnu terena ujednačenog nagiba.

<a id="cl151-st2"></a>Broj kontrolnih tačaka zavisi od propisane relativne visinske tačnosti DVM-a.

<a id="cl151-st3"></a>Određivanje relativne visinske tačnosti vrši se upoređenjem visinskih razlika dobijenih na osnovu tačaka DVM-a i visinskih razlika dobijenih na osnovu kontrolnih tačaka na identičnim pozicijama.

###### Član 152

<a id="cl152-st1"></a>Kontrola visinske tačnosti DVM-a formiranog na osnovu izohipsi može se vršiti manuelno ili automatski.

<a id="cl152-st2"></a>Ukoliko se kontrola visinske tačnosti DVM-a iz stava 1. ovog člana vrši automatski, potrebno je izvršiti konverziju izohipsi u TIN strukturu podataka radi određivanja visina interpolacijom na pozicijama kontrolnih tačaka.

###### Član 153

<a id="cl153-st1"></a>Pojedinačna odstupanja prilikom upoređivanja visina tačaka DVM-a i visina istih tačaka određenih iz nezavisnih izvora, moraju biti manja od trostruke vrednosti srednje kvadratne greške visina DVM-a.

<a id="cl153-st2"></a>Srednja kvadratna greška visina DVM-a utvrđena u postupku kontrole visinske tačnosti DVM-a ne sme biti veća od srednje kvadratne greške visine DVM-a koja je propisana projektnim zadatkom, odnosno glavnim projektom.

<a id="cl153-st3"></a>Srednja kvadratna greška visina SRB_DMT-a ne sme biti veća od 1,5 m.

###### Član 154

<a id="cl154-st1"></a>Kontrola formiranja pojedinačnih fajlova DVM-a naročito obuhvata:

- 1) kontrolu kompletnosti i potpunosti podataka;
- 2) kontrolu formata podataka;
- 3) kontrolu granice područja za koju je formiran pojedinačni fajl DVM-a i oznake pojedinačnih fajlova DVM-a;
- 4) kontrolu georeferenciranja podataka DVM-a.

#### 2. Digitalni ortofoto

###### Član 155

<a id="cl155-st1"></a>Digitalni ortofoto (u daljem tekstu: DOF) izrađuje se za potrebe geodetsko-katastarskog informacionog sistema, nacionalne infrastrukture geoprostornih podataka, kao i za potrebe formiranja osnovnog topografskog modela i izrade osnovne državne karte i ostalih karata, shodno Zakonu.

<a id="cl155-st2"></a>DOF je obavezan sadržaj topografsko-kartografske baze podataka iz člana 137. stav 2. ovog pravilnika.

###### Član 156 – 2.1. Tehnička dokumentacija

<a id="cl156-st1"></a>Projektni zadatak za izradu glavnog projekta izrade DOF-a, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije, sadrži i:

- 1) opis područja sa topografskim karakteristikama;
- 2) tip i namenu DOF-a;
- 3) opis izvora podataka za izradu DOF-a;
- 4) spektralnu rezoluciju;
- 5) radiometrijsku rezoluciju;
- 6) prostornu rezoluciju DOF-a (GSD);
- 7) srednju kvadratnu grešku položajnih koordinata DOF-a;
- 8) prostorni referentni sistem u kome će se georeferencirati podaci DOF-a;
- 9) način formiranja podataka DOF-a.

###### Član 157

<a id="cl157-st1"></a>Glavni projekat izrade DOF-a, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije, sadrži i:

- 1) način prikupljanja podataka za potrebe izrade DOF-a sa prethodnom ocenom tačnosti;
- 2) način prikupljanja podataka DVM-a za potrebe izrade DOF-a sa prethodnom ocenom tačnosti;
- 3) način izrade DOF-a sa prethodnom ocenom tačnosti;
- 4) kontrole kvaliteta, način njihovog sprovođenja i kriterijume prihvatljivosti za svaku vrstu kontrole po fazama izrade DOF-a;
- 5) način formiranja pojedinačnog DOF-a sa preglednom skicom;
- 6) način organizacije i format podataka DOF-a.

###### Član 158

<a id="cl158-st1"></a>Tehnički izveštaj o izvršenim radovima iz glavnog projekta naročito obuhvata:

- 1) detaljne opise podataka, primenjenih metoda i postupaka u izradi DOF-a prema fazama predviđenim glavnim projektom;
- 2) podatke o sofvterima koji su korišćeni za izradu DOF-a (naziv, verzija, proizvođač, broj licence i dr.);
- 3) izveštaj o izvršenim kontrolama kvaliteta u svim fazama izrade DOF-a;
- 4) spisak fajlova pojedinačnog DOF-a koji sadrži: redni broj, oznaku i format fajlova, vrstu i oznaku medija na kojima se nalaze podaci DOF-a;
- 5) preglednu skicu formiranog DOF-a sa prikazom granice zadatka, granicama područja za koja su formirani pojedinačni fajlovi DOF-a i oznakama tih fajlova.

###### Član 159 – 2.2. Tehnički normativi

<a id="cl159-st1"></a>Osnovni kvalitativni parametri koji definišu DOF jesu: prostorna rezolucija (GSD), srednja kvadratna greška položajnih koordinata i radiometrijska rezolucija DOF-a.

<a id="cl159-st2"></a>Prostorna rezolucija DOF-a određuje se u zavisnosti od namene DOF-a i treba da bude manja ili jednaka vrednosti 0,5·d0, gde je d0 dimenzija najmanjeg objekta koji će biti identifikovan na DOF-u.

<a id="cl159-st3"></a>Srednja kvadratna greška položajnih koordinata DOF-a (mE, mN) određuje se u zavisnosti od namene DOF-a i može biti u intervalu 0,5·GSD – 3,0·GSD.

<a id="cl159-st4"></a>Radiometrijska rezolucija DOF-a mora biti najmanje 8 bita po kanalu boje.

<a id="cl159-st5"></a>Pored parametara iz stava 1. ovog člana, DOF mogu da definišu i radijalno pomeranje slike objekata i dimenzije DOF-a.

<a id="cl159-st6"></a>Radijalno pomeranje slike objekata odnosi se na prosečnu visinu objekata na području za koji se izrađuje DOF.

###### Član 160

<a id="cl160-st1"></a>Izrada DOF-a obuhvata sledeće faze:

- 1) prikupljanje podataka;
- 2) prikupljanje podataka DVM-a;
- 3) ortorektifikaciju prikupljenih snimaka;
- 4) mozaikovanje ortorektifikovanih snimaka;
- 5) radiometrijsku korekciju mozaika;
- 6) formiranje pojedinačnog DOF-a (isecanje, označavanje i georeferenciranje).

###### Član 161 – 2.2.1. Prikupljanje podataka

<a id="cl161-st1"></a>Prikupljanje podataka aerofotogrametrijskom metodom i metodom daljinske detekcije za potrebe izrade DOF-a vrši se u skladu sa odredbama čl. 7. do 81, odnosno od čl. 82. do 94. ovog pravilnika.

###### Član 162 – 2.2.2. Prikupljanje podataka DVM-a

<a id="cl162-st1"></a>Za izradu DOF-a koristi se digitalni model terena (u daljem tekstu: DMT), odnosno digitalni model površi (u daljem tekstu: DMP) ili kombinacija ova dva tipa DVM-a.

<a id="cl162-st2"></a>Prikupljanje podataka DVM-a vrši se u skladu sa odredbama čl. 139. do 154. ovog pravilnika.

###### Član 163

<a id="cl163-st1"></a>Tip, tačnost i stepen aproksimacije DVM-a moraju da budu u skladu sa karakteristikama DOF-a.

<a id="cl163-st2"></a>Dozvoljeno odstupanje visina, odnosno tačnost DVM-a (Δh) određuje se u odnosu na dozvoljenu vrednost radijalne pozicione greške DOF-a (ΔR0).

<a id="cl163-st3"></a>Približna vrednost dozvoljenog odstupanja visina DVM-a računa se po formuli:

<a id="cl163-st4"></a>gde su:

<a id="cl163-st5"></a>r – radijalno odstupanje tačke od nadira slike

<a id="cl163-st6"></a>ccam – konstanta kamere.

<a id="cl163-st7"></a>Radijalna poziciona greška na DOF-u mora da bude manja ili jednaka srednjoj kvadratnoj grešci položajnog odstupanja DOF-a () koja se računa po formuli:

<a id="cl163-st8"></a>gde je projektnim zadatkom zadata srednja kvadratna greška položajnih koordinata DOF-a.

###### Član 164 – 2.2.3. Ortorektifikacija prikupljenih snimaka

<a id="cl164-st1"></a>Postupak ortorektifikacije snimaka realizuje se na osnovu parametara orijentacije snimaka i odgovarajućeg DVM-a.

<a id="cl164-st2"></a>Ako postoje značajnije radiometrijske razlike između snimaka, pre postupka ortorektifikacije potrebno je izvršiti njihovo radiometrijsko ujednačavanje.

<a id="cl164-st3"></a>U postupku ortorektifikacije snimaka dobijenih površinskim senzorom, aktivno područje svakog snimka treba da predstavlja područje snimka umanjeno za 5–15% od njegovih ivica, u zavisnosti od veličine podužnog i poprečnog preklopa, tako da se ne ugrozi preklop neophodan za uklapanje snimaka u ortofoto mozaik.

<a id="cl164-st4"></a>Visine središta piksela na ortorektifikovanim snimcima proračunavaju se na osnovu DVM-a u odgovarajućem interpolacionom postupku.

<a id="cl164-st5"></a>Ortorektifikacija snimaka za potrebe izrade true ortofotoa vrši se na osnovu DMP.

###### Član 165 – 2.2.4. Mozaikovanje ortorektifikovanih snimaka

<a id="cl165-st1"></a>Mozaikovanje ortorektifikovanih snimaka vrši se tako da linija spajanja ne bude vidljiva na ortofoto mozaiku, odnosno da ortofoto mozaik ne sadrži radiometrijske i geometrijske greške.

<a id="cl165-st2"></a>U postupku izrade true ortofoto mozaika mrtvi uglovi na snimcima ispunjavaju se odgovarajućim sadržajem sa susednih ortorektifikovanih snimaka.

<a id="cl165-st3"></a>Prilikom definisanja linija spajanja ortorektifikovanih snimaka potrebno je pridržavati se sledećih pravila:

- 1) linije spajanja ne smeju presecati zgrade i druge objekte koji nisu sadržani u DVM-u;
- 2) duple prikaze sadržaja treba izbegavati (npr. objekti u pokretu);
- 3) liniju spajanja treba definisati duž linijskih objekata (putevi, reke i sl.), kada preklopi ortorektifikovanih snimaka to dozvoljavaju;
- 4) površine homogene teksture (njive, šume i sl.) ne treba presecati ukoliko preklopi ortorektifikovanih snimaka to dozvoljavaju.

###### Član 166 – 2.2.5. Radiometrijska korekcija mozaika

<a id="cl166-st1"></a>Posle definisanja linije spajanja potrebno je izvršiti radiometrijsko ujednačavanje spojenih ortorektifikovanih snimaka.

<a id="cl166-st2"></a>Radi izrade ortofoto mozaika odgovarajućeg radiometrijskog kvaliteta, potrebno je umanjiti efekte refleksije, hot spots-a, vinjetiranja i dr.

###### Član 167 – 2.2.6. Formiranje pojedinačnog DOF-a

<a id="cl167-st1"></a>Parametri georeferenciranja podataka DOF-a, format podataka, područje za koje se formiraju pojedinačni fajlovi DOF-a i njihove oznake definišu se projektnim zadatkom.

<a id="cl167-st2"></a>Formiranje pojedinačnog DOF-a obuhvata kreiranje dva fajla, i to:

- 1) fajla koji sadrži digitalnu sliku DOF-a;
- 2) fajla koji sadrži podatke o georefernciranju DOF-a.

<a id="cl167-st3"></a>Format rasterskog fajla za DOF je nekomprimovani TIFF format.

<a id="cl167-st4"></a>Format za čuvanje parametara georeferenciranja pojedinačnog DOF-a jeste TFW format, koji sadrži podatke o prostornoj rezoluciji, stepenu rotacije ili asimetrije i koordinate centra gornjeg levog piksela DOF-a.

<a id="cl167-st5"></a>Formiranje pojedinačnog DOF-a vrši se u zavisnosti od GSD-a i u skladu sa odredbama podzakonskog akta kojim je uređena podela na listove karata i planova u državnoj projekciji.

<a id="cl167-st6"></a>Fajlovi iz stava 2. ovog člana označavaju se oznakama lista karte ili plana u državnoj projekciji.

<a id="cl167-st7"></a>Za skup pojedinačnih fajlova DOF-a za određeno područje, koji imaju identične karakteristike, izrađuje se fajl koji sadrži metapodatke o DOF-u tog područja.

<a id="cl167-st8"></a>Za područje izrade DOF-a izrađuje se pregledna skica koja naročito sadrži:

- 1) granicu područja;
- 2) granice područja pojedinačnih DOF-ova;
- 3) oznake pojedinačnih fajlova DOF-a.

<a id="cl167-st9"></a>Površine pojedinačnog DOF-a koje nisu pokrivene sadržajem reprezentuju se DN vrednošću 255.

###### Član 168 – 2.3. Kontrola kvaliteta DOF-a

<a id="cl168-st1"></a>Kontrola kvaliteta DOF-a obavlja se u svim fazama izrade DOF-a i obuhvata:

- 1) kontrolu prikupljenih podataka;
- 2) kontrolu DVM-a;
- 3) kontrolu izrade DOF-a (ortorektifikacija, mozaikovanje, radiometrijska korekcija i formiranje pojedinačnog DOF-a).

<a id="cl168-st2"></a>O izvršenim kontrolama iz stava 1. ovog člana izrađuju se izveštaji koji naročito sadrže:

- 1) predmet kontrole;
- 2) obim kontrole (veličina uzorka ili kompletno);
- 3) način sprovođenja kontrole;
- 4) činjenice utvrđene prilikom kontrole;
- 5) ispunjenost kriterijuma prihvatljivosti;
- 6) mere za otklanjanje nedostataka;
- 7) priloge;
- 8) datum kontrole;
- 9) podatke o licu koje je izvršilo kontrolu.

###### Član 169

<a id="cl169-st1"></a>Kontrola izrade DOF-a obuhvata naročito:

- 1) kontrolu kompletnosti i potpunosti podataka;
- 2) kontrolu formata i oznaka rasterskih fajlova;
- 3) kontrolu memorijske veličine fajlova i dimenzija;
- 4) kontrolu ispravnosti informacija o georeferenciranju;
- 5) kontrolu geometrije;
- 6) kontrolu radiometrije;
- 7) kontrolu položajnih koordinata.

<a id="cl169-st2"></a>O izvršenoj kontroli iz stava 1. ovog člana sastavlja se izveštaj koji sadrži i:

- 1) preglednu skicu rasporeda kontrolnih tačaka i spisak koordinata kontrolnih tačaka;
- 2) tabelarni prikaz analize tačnosti položajnih koordinata DOF-a.

###### Član 170

<a id="cl170-st1"></a>Ako se u postupku kontrole kvaliteta DOF-a uoče greške u geometriji prikazanog sadržaja, nastale kao posledica korišćenja neodgovarajućeg DVM-a, iste se moraju otkloniti korigovanjem DVM-a.

<a id="cl170-st2"></a>Ako se u postupku kontrole kvaliteta DOF-a uoče odstupanja detalja unutar DOF-a ili između susednih DOF-ova, nastala kao posledica loše kreiranih linija spajanja ortorektifikovanih snimaka, ista se moraju otkloniti korigovanjem linija spajanja.

###### Član 171

<a id="cl171-st1"></a>Kontrola radiometrije DOF-a obuhvata proveru radiometrijske ujednačenosti sadržaja svakog pojedinačnog DOF-a, kao i njihovu međusobnu radiometrijsku ujednačnost.

<a id="cl171-st2"></a>Ako se kontrolom iz stava 1. ovog člana utvrdi da sadržaj nije radiometrijski ujednačen ili je izvršeno korigovanje linija spajanja, vrši se ponovno radiometrijsko ujednačavanje sadržaja.

###### Član 172

<a id="cl172-st1"></a>Kontrola tačnosti položajnih koordinata DOF-a vrši se preko kontrolnih tačaka koje moraju biti određene sa najmanje trostruko većom tačnošću od zadate tačnosti položajnih koordinata DOF-a.

<a id="cl172-st2"></a>Izbor i raspored kontrolnih tačaka vrši se tako da budu ravnomerno raspoređene u okviru područja izrade DOF-a, da se nalaze na područjima različitih topografskih karakteristika, da je moguće izvršiti njihovu nedvosmislenu identifikaciju, da se ne nalaze u zonama radijalnih pomeranja slike objekata i mrtvih uglova i u blizini orijentacionih tačaka.

<a id="cl172-st3"></a>Minimalan broj kontrolnih tačaka je 5 za područje izrade DOF-a.

<a id="cl172-st4"></a>Pojedinačna odstupanja položajnih koordinata DOF-a od položajnih koordinata kontrolnih tačaka moraju da budu manja od trostruke vrednosti srednje kvadratne greške položajnih koordinata DOF-a.

<a id="cl172-st5"></a>Srednja kvadratna greška položajnih koordinata DOF-a mora da bude jednaka ili manja od tačnosti položajnih koordinata DOF-a zadatih projektnim zadatkom.

#### 3. Osnovni topografski model

###### Član 173

<a id="cl173-st1"></a>Osnovni topografski model (u daljem tekstu: OTM) jeste skup podataka koga čine topografski podaci u vektorskom obliku prikupljeni u skladu sa odgovarajućim modelom podataka i predstavlja obavezan sadržaj topografsko-kartografske baze podataka.

<a id="cl173-st2"></a>Topografski podaci u vektorskom obliku prikupljaju se sa dva nivoa detaljnosti, i to: nivoom detaljnosti koji odgovara razmeri 1:5 000 za područja za koja se izrađuje osnovna državna karta (u daljem tekstu: ODK) i sa nivoom detaljnosti koji odgovara razmeri 1:20 000 za teritoriju Republike Srbije.

<a id="cl173-st3"></a>Područja za koje se prikuplja skup podataka za izradu ODK propisuju se projektnim zadatkom.

###### Član 174

<a id="cl174-st1"></a>Osnovni topografski model naročito sadrži sledeće tematske celine:

- 1) Objekti;
- 2) Saobraćajna mreža;
- 3) Hidrografija;
- 4) Zemljišni pokrivač;
- 5) Reljef.
- 6) Vodovi.

<a id="cl174-st2"></a>Tematska celina Objekti obuhvata zgrade, industrijska i privredna postrojenja i ostale objekte (groblja, rezervoari, sportski objekti, ograde, spomenici i dr.).

<a id="cl174-st3"></a>Tematska celina Saobraćajna mreža obuhvata putnu i železničku mrežu sa pratećim objektima i žičare.

<a id="cl174-st4"></a>Tematska celina Hidrografija obuhvata stajaće i tekuće vode i prateće objekte.

<a id="cl174-st5"></a>Tematska celina Zemljišni pokrivač obuhvata tipove zemljišta, vegetaciju, kultivisano zemljište, drvorede i markantno drveće.

<a id="cl174-st6"></a>Tematska celina Reljef obuhvata prelomne linije terena (prirodne i veštačke), kote i karakteristične tačke reljefa (vrhovi, jame, pećine, prevoji i markantne stene).

<a id="cl174-st7"></a>Tematska celina Vodovi obuhvata nadzemne objekte infrastrukture komunalnih mreža (prenos električne energije, vodovod, naftovod, gasovod, toplovod i turbinske cevi).

###### Član 175

<a id="cl175-st1"></a>Osnovni element OTM-a jeste topografski objekat.

<a id="cl175-st2"></a>Osnovni tipovi topografskih objekata su:

- 1) tačkasti;
- 2) linijski;
- 3) površinski.

<a id="cl175-st3"></a>Topografski objekti određeni su prostornom geometrijom i tematskim karakteristikama (atributima).

<a id="cl175-st4"></a>OTM sadrži i geografska i druga imena kao atributske vrednosti topografskih objekata iz tematskih celina navedenih u članu 174. stav 1. ovog pravilnika.

###### Član 176

<a id="cl176-st1"></a>Srednja kvadratna greška položajnih koordinata (mE, mN) i visine (mh) sadržaja OTM-a ne sme biti veća od vrednosti datih u Tabeli 4.

<a id="cl176-st2"></a>Tabela 4.

<a id="cl176-st3"></a>mE

<a id="cl176-st4"></a>mN

<a id="cl176-st5"></a>mh

<a id="cl176-st6"></a>1 m

<a id="cl176-st7"></a>1 m

##### 1,5 m

###### Član 177 – 3.1. Tehnički normativi

<a id="cl177-st1"></a>Formiranje OTM-a obuhvata sledeće faze:

- 1) prikupljanje podataka za potrebe formiranja OTM-a;
- 2) prikupljanje sadržaja OTM-a.

###### Član 178 – 3.1.1. Prikupljanje podataka za potrebe formiranja OTM-a

<a id="cl178-st1"></a>Prikupljanje podataka aerofotogrametrijskom metodom snimanja za potrebe formiranja OTM-a vrši se u skladu sa odredbama čl. 7. do 81. ovog pravilnika.

<a id="cl178-st2"></a>Za prikupljanje podataka za potrebe formiranja OTM-a mogu se koristiti i ostale geodetske metode merenja koje se primenjuju u državnom premeru, kao i druge metode prikupljanja, pod uslovom da zadovoljavaju zahtevanu tačnost.

###### Član 179 – 3.1.2. Prikupljanje sadržaja OTM-a

<a id="cl179-st1"></a>Prikupljanje sadržaja OTM-a vrši se kartiranjem u stereomodelu.

<a id="cl179-st2"></a>Za prikupljanje sadržaja OTM-a mogu se koristiti i podaci dobijeni ostalim geodetskim metodama merenja.

<a id="cl179-st3"></a>Sadržaj OTM-a, koji se ne može prikupiti na način iz st. 1. i 2. ovog člana, prikuplja se terenskom dešifracijom i verifikacijom i iz drugih izvora (važeći propisi o kategorizaciji i označavanju puteva, železnica, plovnih vodotokova i drugih saobraćajnica, statistički podaci o broju stanovnika naseljenih mesta, katastar nepokretnosti, podaci o hidrografiji, registar geografskih imena, adresni registar i dr.), kao i sa postojećih planova i karata.

###### Član 180

<a id="cl180-st1"></a>Kartiranje u stereomodelu jeste postupak prikupljanja sadržaja OTM na radnim stanicama za stereorestituciju, pri čemu se kartirani topografski objekti razvrstavaju po tematskim celinama iz člana 174. stav 1. ovog pravilnika.

<a id="cl180-st2"></a>Rezultat kartiranja u stereomodelu jesu trodimenzionalni (3D) vektorski podaci.

<a id="cl180-st3"></a>Topografski objekti kartiraju se u državnom koordinatnom sistemu u ravni projekcije sa visinama registrovanim u državnom visinskom referentnom sistemu.

###### Član 181

<a id="cl181-st1"></a>Za potrebe prikupljanja podataka u postupku terenske dešifracije i verifikacije izrađuju se skice detalja na kojima se iscrtava sadržaj prikupljen u postupku kartiranja u stereomodelu i podaci iz drugih izvora opisani u članu 179. stav 3. ovog pravilnika.

<a id="cl181-st2"></a>Za izradu skice detalja koristi se DOF izrađen na osnovu snimaka korišćenih u postupku kartiranja u stereomodelu.

<a id="cl181-st3"></a>Štampanje skica detalja vrši se na stabilnoj podlozi, otpornoj na cepanje, vodu i dr.

<a id="cl181-st4"></a>Terenska dešifracija i verifikacija može se vršiti prikupljanjem podataka u digitalnom obliku.

###### Član 182

<a id="cl182-st1"></a>Osnovu za podelu na skice detalja predstavlja podela na listove karte razmere 1:5 000 i 1:20 000 u državnoj projekciji.

<a id="cl182-st2"></a>U zavisnosti od razmere karte iz stava 1. ovog člana, jedan list karte može biti podeljen na 2, 8 ili 32 skice detalja sa dimenzijama korisnog prostora 300 h 400 mm.

<a id="cl182-st3"></a>Numeracija skica detalja vrši se u okviru lista karte po redovima, s leva na desno, idući od severa ka jugu.

<a id="cl182-st4"></a>Broj i razmera skica detalja u okviru lista karte utvrđuje se glavnim projektom u zavisnosti od konfiguracije i karakteristika terena.

<a id="cl182-st5"></a>Po završetku radova sve skice detalja dobijaju evidencijske brojeve u okviru područja za koje se formira OTM, idući redom po listovima.

<a id="cl182-st6"></a>Pošto se sve skice poređaju po rastućim brojevima skica u okviru svakog lista karte, a zatim po rastućim oznakama listova karte, dodeljuju im se evidencijski brojevi od jedan naviše.

###### Član 183

<a id="cl183-st1"></a>Opis skice detalja sadrži:

- 1) naziv „Republika Srbija”;
- 2) naziv područja za koje se formira OTM;
- 3) razmeru skice;
- 4) oznaku i naziv lista karte;
- 5) broj skice u okviru lista karte;
- 6) položaj skice u okviru lista karte;
- 7) podatke o licu koje je dešifrovalo skicu detalja i datum dešifrovanja;
- 8) podatke o licu koje je izvršilo pregled skice detalja i datum pregleda;
- 9) naziv organa koji je izradio skicu detalja.

<a id="cl183-st2"></a>Opis skice detalja dat je u Prilogu 3, koji je odštampan uz ovaj pravilnik i čini njegov sastavni deo.

###### Član 184

<a id="cl184-st1"></a>Topografski objekti koji se ne mogu prikazati sa svim detaljima u razmeri skice detalja, prikazuju se u krupnijoj razmeri na istoj skici, ukoliko ima slobodnog prostora, ili na dopunskoj skici detalja koja je istih dimenzija kao i skica detalja.

<a id="cl184-st2"></a>Opis dopunske skice detalja dat je u Prilogu 4, koji je odštampan uz ovaj pravilnik i čini njegov sastavni deo.

<a id="cl184-st3"></a>Dopunske skice detalja dobijaju evidencijske brojeve redom posle poslednjeg iskorišćenog evidencijskog broja skice detalja.

###### Član 185 – 3.2. Kontrola kvaliteta OTM-a

<a id="cl185-st1"></a>Kontrola kvaliteta OTM-a obavlja se u svim fazama formiranja OTM-a i obuhvata:

- 1) kontrolu prikupljenog sadržaja OTM-a;
- 2) kontrolu tačnosti OTM-a.

<a id="cl185-st2"></a>O izvršenim kontrolama iz stava 1. ovog člana izrađuju se izveštaji koji naročito sadrže:

- 1) predmet kontrole;
- 2) obim kontrole (veličina uzorka ili kompletno);
- 3) način sprovođenja kontrole;
- 4) činjenice utvrđene prilikom kontrole;
- 5) ispunjenost kriterijuma prihvatljivosti;
- 6) mere za otklanjanje nedostataka;
- 7) priloge;
- 8) datum kontrole;
- 9) podatke o licu koje je izvršilo kontrolu.

###### Član 186

<a id="cl186-st1"></a>Kontrola prikupljenog sadržaja OTM-a obuhvata naročito:

- 1) kontrolu kvaliteta kartiranja u stereomodelu;
- 2) kontrolu kvaliteta terenske dešifracije i verifikacije;
- 3) kontrolu geometrijske, tematske i topološke konzistentnosti.

###### Član 187

<a id="cl187-st1"></a>Kontrola kvaliteta izvršenog kartiranja vrši se u stereomodelu i podrazumeva kontrolu kompletnosti i ispravnosti prikaza topografskih objekata, vizuelnu proveru horizontalnog i vertikalnog položaja kartiranih topografskih objekata i tematske konzistentnosti.

###### Član 188

<a id="cl188-st1"></a>Kontrola kvaliteta terenske dešifracije i verifikacije obuhvata:

- 1) pregled opisa skica detalja;
- 2) pregled kompletnosti i načina prikaza dešifrovanog i verifikovanog sadržaja na skicama detalja.

<a id="cl188-st2"></a>O izvršenoj kontroli iz stava 1. ovog člana sastavlja se izveštaj koji sadrži i preglednu skicu položaja skica detalja sa podelom na listove karata.

###### Član 189

<a id="cl189-st1"></a>Kontrola geometrijske, tematske i topološke konzistentnosti topografskih objekata vrši se:

- 1) vizuelnim pregledom prikupljenog sadržaja;
- 2) proverom geometrije i atributa;
- 3) topološkim kontrolama.

<a id="cl189-st2"></a>Topološke kontrole obuhvataju proveru i, po potrebi, korigovanje prostornih odnosa između topografskih objekata.

###### Član 190

<a id="cl190-st1"></a>Kontrola tačnosti horizontalnog i vertikalnog položaja kartiranih topografskih objekata, koji čine sadržaj OTM-a, vrši se preko kontrolnih tačaka.

<a id="cl190-st2"></a>Broj kontrolnih tačaka utvrđuje se glavnim projektom, pri čemu na površini od 25 km2 mora biti najmanje jedna kontrolna tačka.

<a id="cl190-st3"></a>Izbor kontrolnih tačaka vrši se tako da budu ravnomerno raspoređene, da se mogu nedvosmisleno identifikovati na terenu i da predstavljaju tačke topografskih objekata koji pripadaju različitim temama.

<a id="cl190-st4"></a>Srednja kvadratna greška razlika koordinata tačaka topografskih objekata i koordinata kontrolnih tačaka mora biti jednaka ili manja od vrednosti datih u Tabeli 4. iz člana 176. ovog pravilnika.

<a id="cl190-st5"></a>O izvršenoj kontroli iz stava 1. ovog člana sastavlja se izveštaj koji sadrži i preglednu skicu rasporeda kontrolnih tačaka i spisak koordinata kontrolnih tačaka.

#### 4. Kartografske baze podataka

###### Član 191

<a id="cl191-st1"></a>Na osnovu sadržaja OTM-a, podataka DMT-a i podataka iz drugih podsistema geodetsko-katastarskog informacionog sistema Zavoda (osnovni geodetski radovi, registar državne granice, registar prostornih jedinica, adresni registar, registar geografskih imena i dr.) formiraju se kartografske baze podataka za razmere 1:5 000 (KB5) i 1:20 000 (KB20).

<a id="cl191-st2"></a>Za potrebe formiranja kartografskih baza podataka iz stava 1. ovog člana koristi se DMT izrađen u skladu sa odredbama čl. 139. do 154. ovog pravilnika.

###### Član 192

<a id="cl192-st1"></a>Pored tematskih celina, u koje je razvrstan sadržaj OTM-a iz člana 174. stav 1. ovog pravilnika, kartografske baze podataka sadrže i tematske celine:

- 1) geodetska osnova;
- 2) podela na listove;
- 3) granice prostornih jedinica;
- 4) geografska i druga imena.

<a id="cl192-st2"></a>Tematska celina Geodetska osnova obuhvata tačke geodetske osnove, njihove oznake i visine.

<a id="cl192-st3"></a>Tematska celina Podela na listove obuhvata podelu na listove karata u državnoj projekciji i nazive i oznake listova.

<a id="cl192-st4"></a>Tematska celina Granice prostornih jedinica obuhvata granice prostornih jedinica (republike, pokrajine, grada, opštine, gradske opštine, katastarske opštine i zaštićenog područja).

<a id="cl192-st5"></a>Tematska celina Geografska i druga imena obuhvata nazive naseljenih mesta, zvanih mesta, planina, brda i drugih oblika reljefa, vodenih površina, vodenih tokova i drugih hidrografskih oblika, saobraćajnica i infrastrukturnih i drugih objekata.

<a id="cl192-st6"></a>Tematska celina Reljef, pored podataka navedenih u članu 174. stav 6. ovog pravilnika, sadrži i izohipse odgovarajuće ekvidistancije generisane na osnovu podataka DMT-a čija srednja kvadratna greška mora biti manja od 1/3 ekvidistancije.

###### Član 193

<a id="cl193-st1"></a>Osnovni tipovi topografskih objekata, koji čine sadržaj kartografskih baza, jesu:

- 1) tačkasti;
- 2) linijski;
- 3) površinski;
- 4) tekstualni.

###### Član 194

<a id="cl194-st1"></a>Kartografske baze za razmere 1:50 000, 1:100 000 i 1:250 000 formiraju se na sledeći način:

- 1) kartografska baza podataka za razmeru 1:50 000 (KB50) formira se generalizacijom sadržaja KB20;
- 2) kartografska baza podataka za razmeru 1:100 000 (KB100) formira se generalizacijom sadržaja KB50;
- 3) kartografska baza podataka za razmeru 1:250 000 (KB250) formira se generalizacijom sadržaja KB100.

<a id="cl194-st2"></a>Kartografske baze za razmere 1:100 000 i 1:250 000 mogu se formirati i na osnovu podataka prikupljenih digitalizacijom sa postojećih topografskih karata i DOF-a, kao i podataka DMT-a i drugih podsistema geodetsko-katastarskog informacionog sistema Zavoda.

<a id="cl194-st3"></a>O izvršenim radovima na formiranju kartografske baze izrađuje se izveštaj.

#### 5. Državne karte

###### Član 195

<a id="cl195-st1"></a>Na osnovu podataka kartografskih baza iz čl. 191. i 194. ovog pravilnika Zavod izrađuje državne karte (u daljem tekstu: DK) i to:

- 1) ODK;
- 2) topografske karte u razmeri 1:20 000, 1:50 000, 1:100 000 i 1:250 000.

<a id="cl195-st2"></a>Na osnovu podataka KB5 Zavod izrađuje ODK razmere 1:5 000 i 1:10 000.

<a id="cl195-st3"></a>Razmera ODK za određeno područje utvrđuje se projektnim zadatkom.

<a id="cl195-st4"></a>Na osnovu podataka KB20 može se izraditi i topografska karta razmere 1:25 000.

<a id="cl195-st5"></a>Karte iz stava 1. ovog člana izrađuju se u državnoj projekciji i prikazuju se u digitalnom i analognom obliku u sistemu neprekidnog niza listova karata za teritoriju Republike Srbije, odnosno za izabrano područje.

<a id="cl195-st6"></a>Podela na listove, dodeljivanje naziva i oznaka za DK vrši se u skladu sa podzakonskim aktom kojim se uređuje podela na listove karata i planova u državnoj projekciji.

###### Član 196 – 5.1. Tehnički normativi

<a id="cl196-st1"></a>Izrada DK obuhvata sledeće faze:

- 1) simbolizaciju sadržaja kartografske baze;
- 2) kartografsku obradu simbolizovanog sadržaja;
- 3) pripremu za štampu.

###### Član 197 – 5.1.1. Simbolizacija sadržaja kartografske baze

<a id="cl197-st1"></a>Simbolizacija sadržaja kartografske baze podataka za određenu razmeru DK vrši se u skladu sa Kartografskim ključem za državne karte koji se objavljuje na internet stranici Zavoda.

###### Član 198 – 5.1.2. Kartografska obrada simbolizovanog sadržaja

<a id="cl198-st1"></a>Kartografska obrada simbolizovanog sadržaja vrši se radi poboljšanja čitljivosti karte.

###### Član 199 – 5.1.3. Priprema za štampu

<a id="cl199-st1"></a>Priprema za štampu DK po listovima obuhvata izradu opisa lista i uklapanje kartografskog sadržaja u okvir lista.

<a id="cl199-st2"></a>U okvirnom prostoru lista DK, pored kartografskog sadržaja, prikazuje se i koordinatna mreža.

<a id="cl199-st3"></a>Na rastojanju od 10 mm od okvira lista DK iscrtava se spoljna ukrasna linija.

<a id="cl199-st4"></a>U prostoru između okvira i spoljne ukrasne linije lista DK ispisuju se pravougle i geografske koordinate temena lista karte i koordinatne mreže.

<a id="cl199-st5"></a>Opis lista DK dat je u Kartografskom ključu.

###### Član 200 – 5.2. Kontrola kvaliteta izrade DK

<a id="cl200-st1"></a>Kontrola kvaliteta izrade DK obuhvata:

- 1) kontrolu izvršene simbolizacije u skladu sa Kartografskim ključem;
- 2) kontrolu kompletnosti izvršene simbolizacije;
- 3) kontrolu sadržaja dobijenog u fazi kartografske obrade;
- 4) lekturu i korekturu tekstualnog sadržaja;
- 5) kontrolu sadržaja vanokvirnog prostora lista;
- 6) kontrolu imenovanja i organizacije fajlova.

<a id="cl200-st2"></a>O izvršenim kontrolama iz stava 1. ovog člana izrađuju se izveštaj koji naročito sadrži:

- 1) predmet kontrole;
- 2) obim kontrole (veličina uzorka ili kompletno);
- 3) način sprovođenja kontrole;
- 4) činjenice utvrđene prilikom kontrole;
- 5) ispunjenost kriterijuma prihvatljivosti;
- 6) mere za otklanjanje nedostataka;
- 7) priloge;
- 8) datum kontrole;
- 9) podatke o licu koje je izvršilo kontrolu.

###### Član 201 – 5.3. Tehnička dokumentacija

<a id="cl201-st1"></a>Projektni zadatak za izradu glavnog projekta izrade DK, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije za izvođenje geodetskih radova, sadrži i:

- 1) opis područja za koje se izrađuje DK sa topografskim karakteristikama (konfiguracija terena, procenat uzidanosti i dr);
- 2) ukupnu površinu područja;
- 3) način prikupljanja podataka;
- 4) razmeru, nazive i oznake listova DK;
- 5) ukupan broj listova DK;
- 6) naziv investitora.

###### Član 202

<a id="cl202-st1"></a>Glavni projekat izrade DK, pored sadržaja propisanog podzakonskim aktom kojim se uređuje izrada tehničke dokumentacije za izvođenje geodetskih radova, sadrži i:

- 1) način prikupljanja sadržaja OTM-a, podataka DMT-a i podataka iz drugih podsistema geodetsko-katastarskog informacionog sistema Zavoda;
- 2) kontrole kvaliteta, način njihovog sprovođenja i kriterijume prihvatljivosti za svaku vrstu kontrole po fazama na formiranju OTM-a;
- 3) način formiranja kartografske baze za izradu DK;
- 4) način izrade DK;
- 5) kontrole kvaliteta i način njihovog sprovođenja za svaku od faza pri izradi DK;
- 6) standarde;
- 7) način organizacije i format podataka i način imenovanja fajlova.

###### Član 203

<a id="cl203-st1"></a>Tehnički izveštaj o izvršenim radovima iz glavnog projekta naročito sadrži:

- 1) detaljne opise podataka, primenjenih metoda i postupaka na formiranju OTM-a, podataka DMT-a i podataka iz drugih podsistema geodetsko-katastarskog informacionog sistema Zavoda;
- 2) izveštaj o izvršenim kontrolama kvaliteta OTM-a;
- 3) izveštaj o formiranju kartografske baze;
- 4) izveštaj o izradi DK i izvršenim kontrolama kvaliteta izrade DK;
- 5) podatke o opremi i softverima koji su korišćeni za formiranje OTM-a i kartografske baze i za izradu DK (naziv, verzija, proizvođač, broj licence i dr.);
- 6) spisak fajlova DK koji sadrži redni broj, oznaku i naziv lista DK, imena i formate fajlova za svaki list, vrstu i serijski broj medija na kome se nalaze fajlovi DK;
- 7) preglednu skicu sa podelom na listove DK.

#### 6. Tematske i pregledne karte

###### Član 204

<a id="cl204-st1"></a>Pored karata iz člana 195. ovog pravilnika Zavod izrađuje i pregledne karte u sitnijim razmerama (1:300 000, 1:500 000, 1:750 000 i 1:1 000 000), kao i tematske i ortofoto karte na osnovu podataka topografsko-kartografske baze podataka, kartografskih baza i podataka iz drugih izvora.

<a id="cl204-st2"></a>Karte iz stava 1. ovog člana izrađuju se za teritoriju Republike Srbije, odnosno za izabrano područje.

<a id="cl204-st3"></a>Veličina područja, dimenzije lista, projekcija i način prikupljanja i prikaza sadržaja za područje izrade definišu se glavnim projektom, odnosno projektnim zadatkom.

### IV. STRUČNI NADZOR, PREGLED I PRIJEM RADOVA

###### Član 205

<a id="cl205-st1"></a>Stručni nadzor, pregled i prijem radova kod topografskog premera i izrade topografsko-kartografskih proizvoda vrši se u skladu sa Zakonom, podzakonskim aktom kojim se uređuje način i postupak vršenja stručnog nadzora i pregleda i prijema radova i ovim pravilnikom.

###### Član 206

<a id="cl206-st1"></a>Akt kojim se potvrđuje da je topografski premer izvršen u skladu sa propisima, standardima i tehničkim normativima, naročito sadrži naziv projekta i područja za koje je izvršen topografski premer, kao i spisak dokumentacije i podataka koji su overeni sa serijskim brojevima medija na kojima se nalaze.

###### Član 207

<a id="cl207-st1"></a>Na osnovu podataka iz elaborata topografskog premera i akta iz člana 206. ovog pravilnika, formiraju se metapodaci o podacima topografskog premera.

<a id="cl207-st2"></a>Sadržaj fajla koji sadrži metapodatke o aerofotogrametrijskim snimcima, odnosno satelitskim snimcima dat je u Prilogu 5, koji je odštampan uz ovaj pravilnik i čini njegov sastavni deo.

<a id="cl207-st3"></a>Sadržaj fajla koji sadrži metapodatke o podacima topografskog premera LiDAR metodom dat je u Prilogu 6, koji je odštampan uz ovaj pravilnik i čini njegov sastavni deo.

<a id="cl207-st4"></a>Format fajla koji sadrži metapodatke propisan je podzakonskim aktom kojim se uređuje geodetsko-katastarski informacioni sistem.

###### Član 208

<a id="cl208-st1"></a>Akt kojim se potvrđuje da su radovi na izradi topografsko-kartografskih proizvoda (DVM-a, DOF-a, DK i dr.) izvršeni u skladu sa propisima, standardima i tehničkim normativima, naročito sadrži naziv projekta i područja za koje je proizvod izrađen, kao i spisak pojedinačnih fajlova sa serijskim brojevima medija na kojima se nalaze.

###### Član 209

<a id="cl209-st1"></a>Na osnovu podataka iz tehničkog izveštaja o izvršenim radovima na izradi topografsko-kartografskih proizvoda i akta iz člana 208. ovog pravilnika, formiraju se metapodaci o proizvodu.

<a id="cl209-st2"></a>Sadržaj fajla koji sadrži metapodatke o DVM-u dat je u Prilogu 6, koji je odštampan uz ovaj pravilnik i čini njegov sastavni deo.

<a id="cl209-st3"></a>Sadržaj fajla koji sadrži metapodatke o DOF-u dat je u Prilogu 7, koji je odštampan uz ovaj pravilnik i čini njegov sastavni deo.

<a id="cl209-st4"></a>Sadržaj fajla koji sadrži metapodatke o OTM-u, odnosno o kartografskoj bazi dat je u Prilogu 8, koji je odštampan uz ovaj pravilnik i čini njegov sastavni deo.

<a id="cl209-st5"></a>Sadržaj fajla koji sadrži metapodatke o DK, odnosno o tematskim ili preglednim kartama dat je u Prilogu 9, koji je odštampan uz ovaj pravilnik i čini njegov sastavni deo.

<a id="cl209-st6"></a>Format fajla koji sadrži metapodatke propisan je podzakonskim aktom kojim se uređuje geodetsko-katastarski informacioni sistem.

### V. ARHIVIRANJE I DISTRIBUCIJA

###### Član 210

<a id="cl210-st1"></a>Elaborat i podaci topografskog premera, kao i topografsko-kartografski proizvodi arhiviraju se i distribuiraju sa pratećim metafajlovima, u skladu sa podzakonskim aktom kojim se uređuje način čuvanja, uvida i izdavanja podataka premera i katastra, podzakonskim aktom kojim se uređuje geodetsko-katastarski informacioni sistem i ovim pravilnikom.

###### Član 211

<a id="cl211-st1"></a>Za arhiviranje i distribuciju aerofotogrametrijskih snimaka koristi se TIFF rasterski format, bez deljenja na grupe (eng. tiles), i koji nije podvrgnut rasterskoj kompresiji.

<a id="cl211-st2"></a>Arhiviranje satelitskih snimaka i pratećih podataka (modeli za određivanje parametara orijentacije i metapodaci) vrši se u formatu u kojem su isti isporučeni od strane ovlašćenog distributera.

<a id="cl211-st3"></a>Za arhiviranje podataka topografskog premera LiDAR metodom, odnosno prikupljenog i obrađenog oblaka tačaka, koristi se LAS (Laser File Format) format.

###### Član 212

<a id="cl212-st1"></a>Arhiviranje i distribucija podataka DVM-a vrši se u ASCII formatu za tačke i ESRI Shapefile formatu za strukturne linije.

<a id="cl212-st2"></a>Arhiviranje i distribucija DOF-a vrši se u rasterskom nekomprimovanom TIFF formatu zajedno sa parametrima georeferenciranja u TFW formatu.

<a id="cl212-st3"></a>Arhiviranje i distribucija podataka OTM-a i kartografskih baza vrši se u ESRI Shapefile ili XML formatu.

<a id="cl212-st4"></a>Arhiviranje i distribucija DK, tematskih i preglednih karata vrši se u digitalnom i analognom obliku.

<a id="cl212-st5"></a>Arhiviranje i distribucija DK, tematskih i preglednih karata u digitalnom obliku vrši se u rasterskom nekomprimovanom TIFF formatu zajedno sa parametrima georeferenciranja u TFW formatu.

### VI. PRELAZNE I ZAVRŠNE ODREDBE

###### Član 213

<a id="cl213-st1"></a>Poslovi topografskog premera, koji su započeti, a nisu završeni do dana stupanja na snagu ovog pravilnika, završiće se u skladu sa propisima koji su važili do dana stupanja na snagu ovog pravilnika.

###### Član 214

<a id="cl214-st1"></a>Danom stupanja na snagu ovog pravilnika prestaju da važe Pravilnik o topografskom premeru i topografsko-kartografskim proizvodima („Službeni glasnik RS”, broj 90/12) i Pravilnik o digitalnom ortofotou („Službeni glasnik RS”, broj 27/10).

<a id="cl214-st2"></a>Danom stupanja na snagu ovog pravilnika prestaju da važe odredbe Pravilnika o planovima i kartama („Službeni glasnik RS”, broj 27/00) u delu koji se odnosi na topografske i pregledne karte.

###### Član 215

<a id="cl215-st1"></a>Ovaj pravilnik stupa na snagu osmog dana od dana objavljivanja u „Službenom glasniku Republike Srbije”.

## Potpis i prilozi (posle člana 215)

01 broj 95-96/2014

U Beogradu, 30. decembra 2014. godine

V.d. direktor,

prof. dr Zoran Popović, s.r.

Prilog 1 - Dimenzija i oblik fotosignala

Prilog 2 - Zapisnik o fotosignalizaciji

Prilog 3 - Skica detalja

Prilog 4 - Dopunska skica detalja

Prilog 5 - SADRŽAJ METAFAJLA (metapodaci o aerofotogrametrijskim snimcima, odnosno satelitskim snimcima)

Prilog 6 - SADRŽAJ METAFAJLA (metapodaci o podacima topografskog premera LiDAR metodom, odnosno DVM-om)

Prilog 7 - SADRŽAJ METAFAJLA (metapodaci o DOF-u)

Prilog 8 - SADRŽAJ METAFAJLA (metapodaci o OTM-u, odnosno kartografskoj bazi)

Prilog 9 - SADRŽAJ METAFAJLA (metapodaci o DK, odnosno tematskoj ili preglednoj karti)
