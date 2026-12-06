# Stručne ocene nalaza: uputstvo za pravnike

Sistem automatski pronalazi moguće neusklađenosti između propisa (nalazi
`K-…` potvrđeni u Lean-u i heuristički kandidati `H-…`). Za sada se ocenjuju
samo `K-…` nalazi: oznake heurističkih kandidata zavise od redosleda u
`kolizije/kandidati.json` i menjaju se kada se korpus proširi, pa bi se
potpisana ocena mogla tiho premestiti na drugi par odredbi. Mašina može da
dokaže šta tekst kaže, ali ne može da presudi kako ga treba tumačiti. Zato uz
svaki nalaz objavljujemo ocene pravnika, sa imenom i proverenim kredencijalom.

## Ko može da oceni

Diplomirani pravnici sa proverljivim stručnim kredencijalom, na primer:
advokati, sudije, tužioci, nastavnici i saradnici pravnih fakulteta i
zaposleni u pravnim službama institucija. Kredencijal proverava održavalac
projekta pre objave, iz javnih izvora (imenik advokatske komore, stranica
fakulteta ili institucije, ORCID).

## Kako se ostavlja ocena

1. Na sajtu otvorite nalaz (stranica **Nalazi**) i kliknite **Dodaj stručnu
   ocenu**. Otvara se formular na GitHub-u sa već upisanom oznakom nalaza. Za
   to je potreban besplatan GitHub nalog.
2. Popunite formular:
   - **Ocena**: saglasno, dopuštena razlika, kolizija, pravna praznina ili
     „ne može se oceniti bez dodatnih činjenica“.
   - **Obrazloženje**: kratko i proverljivo. Navedite pravilo tumačenja
     (*lex superior*, *lex specialis*, *lex posterior*), sudsku praksu,
     mišljenja ili literaturu, sa izvorom.
   - **Odredbe**: po jedna u redu, kao identifikator iz korpusa (dugme
     „Kopiraj link“ uz svaki stav na sajtu), npr. `ustav-rs/cl-114/st-2`. Za
     propise kojih još nema u korpusu napišite pun naziv, član i broj
     „Službenog glasnika RS“.
   - **Ime, zvanje, kredencijal** i, ako postoji, javni link za proveru.
   - **Sukob interesa**: na primer, da li zastupate stranu kojoj ishod ide u
     korist ili ste učestvovali u izradi propisa. Ako ga nema, napišite „nema“.
3. Održavalac proverava kredencijal i formu. Kada doda oznaku `prihvaceno`,
   automatski se otvara PR sa vašom ocenom. Posle spajanja ocena se pojavljuje
   uz nalaz, u delu „Stručne ocene“.

Ako niste vični GitHub-u, pošaljite iste podatke održavaocu, pa će on otvoriti
issue u vaše ime, uz vašu pisanu saglasnost.

## Pravila

- **Ocena je lično mišljenje** autora, nije pravni savet i ne menja status
  nalaza. Status menja samo nova formalizacija u Lean-u ili ispravka korpusa.
- **Više ocena istog nalaza** stoje jedna pored druge, i kad se ne slažu.
  Neslaganje je korisna informacija.
- **Citirajte tačnu verziju**. Nalaz je vezan za tekst zaključno sa određenim
  brojem Sl. glasnika (piše uz citat). Ako se propis u međuvremenu promenio,
  navedite to.
- **Bez ličnih podataka trećih lica** i bez podataka iz konkretnih predmeta.
- **Ton**: stručan, bez ocena o ličnostima.

## Licenca, objava i povlačenje

- Ocena se objavljuje pod licencom
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/deed.sr-latn), uz
  vaše ime, zvanje i kredencijal. Ostali podaci projekta su CC0.
- Repozitorijum je javan, pa je ocena javno dostupna. Na sajtu je sklopljena
  ispod nalaza i vidi je onaj ko istražuje taj nalaz.
- Podaci o ličnosti (ime, zvanje, kredencijal, link) obrađuju se na osnovu
  vašeg pristanka, samo radi objave ocene, u skladu sa Zakonom o zaštiti
  podataka o ličnosti. Pristanak možete povući u svakom trenutku: otvorite
  issue ili pišite održavaocu, i ocena se uklanja iz repozitorijuma i sa sajta.
  Napomena: ranije verzije ostaju u git istoriji i u kopijama repozitorijuma
  koje su drugi već preuzeli.

## Za održavaoce

- Oznake: `strucna-ocena` (dodaje je formular) i `prihvaceno` (dodaje
  održavalac posle provere). Workflow `.github/workflows/strucne-ocene.yml`
  pravi fajl `kolizije/ocene/<nalaz>/<datum>-<autor>-<issue>.json` alatom
  `alati/strucne_ocene.py` i otvara PR.
- Pre oznake `prihvaceno` proverite kredencijal iz javnog izvora i da
  obrazloženje nema lične podatke trećih lica.
- CI (`provera.yml`) proverava sve ocene: format, da nalaz i odredbe postoje.
- Povlačenje: obrišite fajl u novom PR-u i zatvorite issue.
