-- GENERISANO: python3 alati/lean_brojcani.py (ne menjati ručno)
import SerbianLaw.Osnove.Akt
import SerbianLaw.Osnove.Kolizija
import SerbianLaw.Osnove.Granica

/-!
# Brojčani kandidati kolizija

Za svaki par odredbi sa istom veličinom u istom kontekstu (rok, prag, iznos) Lean proverava
da se izdvojene vrednosti razlikuju (`razlicito`, dokaz `decide`). Trajanje je u 1/16 dana
(mesec = 487/16 dana, godina = 5844/16), ostale veličine u stotim delovima jedinice.
Gde tekst određuje granicu, `primer` je vrednost koju jedna odredba dopušta, a druga ne, a `uklopljeno`
odnosno `nespojivo` govori o svim vrednostima (`Osnove/Granica.lean`).
`pravilo` je pravilo koje razliku razrešava prema LLM oceni (`kolizije/ocene-llm.json`): to NIJE dokaz.
-/

namespace SerbianLaw.Kolizije.Brojcani

open SerbianLaw

structure BrojcaniPar where
  prva : Referenca
  druga : Referenca
  /-- Jedinica posle skaliranja (`trajanje` u 1/16 dana; ostalo u stotim delovima). -/
  jedinica : String
  vrednostiPrve : List Nat
  vrednostiDruge : List Nat
  /-- Pravilo koje razrešava razliku po oceni; `none` = izričit izuzetak ili bez pravila. -/
  pravilo : Option Pravilo
  deriving Repr

namespace H_0223ed90

/-- H-0223ed90: Zakon o prevozu putnika u drumskom saobraćaju, čl. 74 st. 1 ↔ Zakon o prevozu u drumskom saobraćaju, čl. 20 st. 1 (od dana početka važenja reda vožnje). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-prevozu-putnika-u-drumskom-saobracaju", clan := "74", stav := 1, tacka := 0, verzija := "9/2020", tekstHash := some "09fa9455b219" }
  druga := { akt := "zakon-o-prevozu-u-drumskom-saobracaju", clan := "20", stav := 1, tacka := 0, verzija := "68/2015", tekstHash := some "2550807f6afa" }
  jedinica := "trajanje"
  vrednostiPrve := [80]
  vrednostiDruge := [48]
  pravilo := some .lexPosterior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 80
def druga : Granica := .najvise 48
/-- 4 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 64 = true ∧ druga.dopusta 64 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_0223ed90

namespace H_05fe7ba8

/-- H-05fe7ba8: Zakon o poreskom postupku i poreskoj administraciji, čl. 159b st. 1 ↔ Zakon o porezima na imovinu, čl. 9 st. 1 (od dana prijema zahteva). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-poreskom-postupku-i-poreskoj-administraciji", clan := "159b", stav := 1, tacka := 0, verzija := "80/2026", tekstHash := some "405fc954ca2c" }
  druga := { akt := "zakon-o-porezima-na-imovinu", clan := "9", stav := 1, tacka := 0, verzija := "94/2024", tekstHash := some "4a29ae49ac7b" }
  jedinica := "trajanje"
  vrednostiPrve := [480]
  vrednostiDruge := [240]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 480
def druga : Granica := .najvise 240
/-- 16 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 256 = true ∧ druga.dopusta 256 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_05fe7ba8

namespace H_0ef34d6e

/-- H-0ef34d6e: Zakon o privrednim društvima, čl. 470 st. 1 ↔ Zakon o Razvojnom fondu Autonomne pokrajine Vojvodine, čl. 14 st. 3 (% ili više od knjigovodstvene vrednosti ukupne). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-privrednim-drustvima", clan := "470", stav := 1, tacka := 0, verzija := "19/2025", tekstHash := some "bb9db9fbc6ac" }
  druga := { akt := "zakon-o-razvojnom-fondu-autonomne-pokrajine-vojvodine", clan := "14", stav := 3, tacka := 0, verzija := "124/2012", tekstHash := some "28147e46054c" }
  jedinica := "%"
  vrednostiPrve := [3000]
  vrednostiDruge := [500]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najmanje 3000
def druga : Granica := .najmanje 500
/-- 5%: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 500 = true ∧ prva.dopusta 500 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_0ef34d6e

namespace H_1164f568

/-- H-1164f568: Zakon o sredstvima za zaštitu bilja, čl. 33 st. 4 ↔ Pravilnik o obrascu i sadržini zahteva za upis u Registar distributera i uvoznika sredstava za zaštitu bilja i sadržini tog registra, čl. 6 st. 2 (od dana nastale promene). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-sredstvima-za-zastitu-bilja", clan := "33", stav := 4, tacka := 0, verzija := "17/2019", tekstHash := some "1d71467d3c53" }
  druga := { akt := "pravilnik-o-obrascu-i-sadrzini-zahteva-za-upis-u-registar-distributera-i-uvoznika-sredstav-2010", clan := "6", stav := 2, tacka := 0, verzija := "44/2018", tekstHash := some "559a89e5d4b8" }
  jedinica := "trajanje"
  vrednostiPrve := [480]
  vrednostiDruge := [240]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 480
def druga : Granica := .najvise 240
/-- 16 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 256 = true ∧ druga.dopusta 256 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_1164f568

namespace H_12a83572

/-- H-12a83572: Zakon o javnim nabavkama, čl. 54 st. 2 ↔ Uredba o javnim nabavkama u oblasti odbrane i bezbednosti, čl. 14 st. 3 (od dana slanja poziva za podnošenje). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnim-nabavkama", clan := "54", stav := 2, tacka := 0, verzija := "92/2023", tekstHash := some "eb2d6c7dafd8" }
  druga := { akt := "uredba-o-javnim-nabavkama-u-oblasti-odbrane-i-bezbednosti", clan := "14", stav := 3, tacka := 0, verzija := "93/2020", tekstHash := some "36e911f2c3c7" }
  jedinica := "trajanje"
  vrednostiPrve := [240, 480]
  vrednostiDruge := [240, 640]
  pravilo := none

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_12a83572

namespace H_14c24b94

/-- H-14c24b94: Zakon o javnim nabavkama, čl. 60 st. 7 ↔ Uredba o javnim nabavkama u oblasti odbrane i bezbednosti, čl. 14 st. 2 (od dana slanja na objavljivanje javnog). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnim-nabavkama", clan := "60", stav := 7, tacka := 0, verzija := "92/2023", tekstHash := some "d3aceeed4508" }
  druga := { akt := "uredba-o-javnim-nabavkama-u-oblasti-odbrane-i-bezbednosti", clan := "14", stav := 2, tacka := 0, verzija := "93/2020", tekstHash := some "c8ab69093bcd" }
  jedinica := "trajanje"
  vrednostiPrve := [320, 480]
  vrednostiDruge := [240]
  pravilo := none

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_14c24b94

namespace H_22d42058

/-- H-22d42058: Zakon o javnim nabavkama, čl. 56 st. 2 ↔ Uredba o javnim nabavkama u oblasti odbrane i bezbednosti, čl. 14 st. 10 (od dana slanja poziva za podnošenje). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnim-nabavkama", clan := "56", stav := 2, tacka := 0, verzija := "92/2023", tekstHash := some "a9c232c62e85" }
  druga := { akt := "uredba-o-javnim-nabavkama-u-oblasti-odbrane-i-bezbednosti", clan := "14", stav := 10, tacka := 0, verzija := "93/2020", tekstHash := some "d3b7befdfd55" }
  jedinica := "trajanje"
  vrednostiPrve := [320, 480]
  vrednostiDruge := [160, 240]
  pravilo := none

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_22d42058

namespace H_2d105563

/-- H-2d105563: Zakon o radu, čl. 108 st. 1 ↔ Poseban kolektivni ugovor za javna i javna komunalna preduzeća čiji je osnivač grad Niš, čl. 47 st. 6 (% od osnovice). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "108", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "e5fb16053305" }
  druga := { akt := "poseban-kolektivni-ugovor-za-javna-i-javna-komunalna-preduzeca-ciji-je-osnivac-grad-nis", clan := "47", stav := 6, tacka := 0, verzija := "37/2019", tekstHash := some "b8d5c3c157f7" }
  jedinica := "%"
  vrednostiPrve := [40, 2600, 11000]
  vrednostiDruge := [50]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_2d105563

namespace H_35c27680

/-- H-35c27680: Zakon o akcizama, čl. 10 st. 15 ↔ Pravilnik o načinu obračunavanja i plaćanja akcize, vrsti, sadržini i načinu vođenja evidencija, dostavljanja podataka i podnošenja poreske prijave, čl. 4 st. 5 (% minimalne akcize na 1). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-akcizama", clan := "10", stav := 15, tacka := 0, verzija := "80/2026", tekstHash := some "1b4534bbe609" }
  druga := { akt := "pravilnik-o-nacinu-obracunavanja-i-placanja-akcize-vrsti-sadrzini-i-nacinu-vodjenja-eviden", clan := "4", stav := 5, tacka := 0, verzija := "69/2026", tekstHash := some "cc97f8f4953d" }
  jedinica := "%"
  vrednostiPrve := [11000, 12000, 13000, 14000, 15000]
  vrednostiDruge := [10000]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .izmedju 11000 15000
def druga : Granica := .tacno 10000
/-- 100% (stope od 2026. godine): druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 10000 = true ∧ prva.dopusta 10000 = false := by decide
theorem nespojivo : ∀ x, ¬ (prva.dopusta x = true ∧ druga.dopusta x = true) :=
  Granica.nespojive_tacna (by decide)
end H_35c27680

namespace H_35dd92b7

/-- H-35dd92b7: Zakon o energetici, čl. 64b st. 3 ↔ Zakon o privrednim društvima, čl. 470 st. 1 (% ili više od knjigovodstvene vrednosti ukupne). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-energetici", clan := "64b", stav := 3, tacka := 0, verzija := "109/2025", tekstHash := some "fcefbd1a498a" }
  druga := { akt := "zakon-o-privrednim-drustvima", clan := "470", stav := 1, tacka := 0, verzija := "19/2025", tekstHash := some "bb9db9fbc6ac" }
  jedinica := "%"
  vrednostiPrve := [1000]
  vrednostiDruge := [3000]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najmanje 1000
def druga : Granica := .najmanje 3000
/-- 10%: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 1000 = true ∧ druga.dopusta 1000 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_35dd92b7

namespace H_36323b3e

/-- H-36323b3e: Zakon o javnim nabavkama, čl. 60 st. 7 ↔ Uredba o javnim nabavkama u oblasti odbrane i bezbednosti, čl. 14 st. 6 (od dana slanja na objavljivanje javnog). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnim-nabavkama", clan := "60", stav := 7, tacka := 0, verzija := "92/2023", tekstHash := some "d3aceeed4508" }
  druga := { akt := "uredba-o-javnim-nabavkama-u-oblasti-odbrane-i-bezbednosti", clan := "14", stav := 6, tacka := 0, verzija := "93/2020", tekstHash := some "de6587fb6b9b" }
  jedinica := "trajanje"
  vrednostiPrve := [320, 480]
  vrednostiDruge := [160, 240]
  pravilo := none

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_36323b3e

namespace H_3e71ad33

/-- H-3e71ad33: Zakon o radu, čl. 115 st. 1 ↔ Poseban  kolektivni ugovor za javna komunalna preduzeća i druga javna preduzeća grada Novog Sada, čl. 36 st. 8 (% prosečne zarade u prethodnih 12 meseci). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "115", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "b82e5c64fe90" }
  druga := { akt := "poseban-kolektivni-ugovor-za-javna-komunalna-preduzeca-i-druga-javna-preduzeca-grada-novog", clan := "36", stav := 8, tacka := 0, verzija := "113/2025", tekstHash := some "194e8730bbdb" }
  jedinica := "%"
  vrednostiPrve := [6500, 10000]
  vrednostiDruge := [7000]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_3e71ad33

namespace H_3f60db52

/-- H-3f60db52: Zakon o civilnoj službi, čl. 53 st. 1 ↔ Zakon o vojnoj, radnoj i materijalnoj obavezi, čl. 68 st. 1 (pre pozivanja). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-civilnoj-sluzbi", clan := "53", stav := 1, tacka := 0, verzija := "88/2009", tekstHash := some "ad6206e7b32c" }
  druga := { akt := "zakon-o-vojnoj-radnoj-i-materijalnoj-obavezi", clan := "68", stav := 1, tacka := 0, verzija := "36/2018", tekstHash := some "40d157b3df43" }
  jedinica := "trajanje"
  vrednostiPrve := [1461]
  vrednostiDruge := [5844]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .tacno 1461
def druga : Granica := .tacno 5844
/-- 12 meseci: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 5844 = true ∧ prva.dopusta 5844 = false := by decide
theorem nespojivo : ∀ x, ¬ (prva.dopusta x = true ∧ druga.dopusta x = true) :=
  Granica.nespojive_tacna (by decide)
end H_3f60db52

namespace H_42b20b1a

/-- H-42b20b1a: Zakon o zdravstvenom osiguranju, čl. 20 st. 1 ↔ Uredba o jedinstvenim metodološkim principima za vođenje matične evidencije, čl. 5 st. 43 (života). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-zdravstvenom-osiguranju", clan := "20", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "c192a267e816" }
  druga := { akt := "uredba-o-jedinstvenim-metodoloskim-principima-za-vodjenje-maticne-evidencije", clan := "5", stav := 43, tacka := 0, verzija := "54/2010", tekstHash := some "bdb8efd1a626" }
  jedinica := "trajanje"
  vrednostiPrve := [105192, 151944]
  vrednostiDruge := [87660]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 105192
def druga : Granica := .najvise 87660
/-- 16 godina (dete van redovnog školovanja): prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 93504 = true ∧ druga.dopusta 93504 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_42b20b1a

namespace H_461e2af5

/-- H-461e2af5: Zakon o državnim službenicima, čl. 55 st. 5 ↔ Pravilnik o popunjavanju izvršilačkih radnih mesta i položaja u Administrativnoj kancelariji Visokog saveta tužilaštva, čl. 9 st. 2 (od dana oglašavanja javnog konkursa u). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-drzavnim-sluzbenicima", clan := "55", stav := 5, tacka := 0, verzija := "80/2026", tekstHash := some "378499e435c8" }
  druga := { akt := "pravilnik-o-popunjavanju-izvrsilackih-radnih-mesta-i-polozaja-u-administrativnoj-kancelari-2024", clan := "9", stav := 2, tacka := 0, verzija := "33/2024", tekstHash := some "204895b64951" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [128]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najmanje 240
def druga : Granica := .najmanje 128
/-- 8 dana: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 128 = true ∧ prva.dopusta 128 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_461e2af5

namespace H_466172d1

/-- H-466172d1: Zakon o javnim nabavkama, čl. 55 st. 6 ↔ Uredba o javnim nabavkama u oblasti odbrane i bezbednosti, čl. 14 st. 2 (od dana slanja na objavljivanje javnog). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnim-nabavkama", clan := "55", stav := 6, tacka := 0, verzija := "92/2023", tekstHash := some "bd3398379bec" }
  druga := { akt := "uredba-o-javnim-nabavkama-u-oblasti-odbrane-i-bezbednosti", clan := "14", stav := 2, tacka := 0, verzija := "93/2020", tekstHash := some "c8ab69093bcd" }
  jedinica := "trajanje"
  vrednostiPrve := [320, 480]
  vrednostiDruge := [240]
  pravilo := none

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_466172d1

namespace H_49a747a9

/-- H-49a747a9: Zakon o akcizama, čl. 14v st. 3 ↔ Pravilnik o načinu obračunavanja i plaćanja akcize, vrsti, sadržini i načinu vođenja evidencija, dostavljanja podataka i podnošenja poreske prijave, čl. 4 st. 6 (% minimalne akcize na 1). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-akcizama", clan := "14v", stav := 3, tacka := 0, verzija := "80/2026", tekstHash := some "64976b7d17f8" }
  druga := { akt := "pravilnik-o-nacinu-obracunavanja-i-placanja-akcize-vrsti-sadrzini-i-nacinu-vodjenja-eviden", clan := "4", stav := 6, tacka := 0, verzija := "69/2026", tekstHash := some "1554676e49f7" }
  jedinica := "%"
  vrednostiPrve := [11000, 12000, 13000, 14000, 15000]
  vrednostiDruge := [10000]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .izmedju 11000 15000
def druga : Granica := .tacno 10000
/-- 100% (stope od 2026. godine): druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 10000 = true ∧ prva.dopusta 10000 = false := by decide
theorem nespojivo : ∀ x, ¬ (prva.dopusta x = true ∧ druga.dopusta x = true) :=
  Granica.nespojive_tacna (by decide)
end H_49a747a9

namespace H_5070ad88

/-- H-5070ad88: Zakon o javnom tužilaštvu, čl. 111 st. 4 ↔ Pravilnik o kriterijumima i pokazateljima vrednovanja rada glavnog javnog tužioca i javnog tužioca, čl. 62 st. 1 (od dana prijema odluke). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnom-tuzilastvu", clan := "111", stav := 4, tacka := 0, verzija := "80/2026", tekstHash := some "a73a31cabfe9" }
  druga := { akt := "pravilnik-o-kriterijumima-i-pokazateljima-vrednovanja-rada-glavnog-javnog-tuzioca-i-javnog", clan := "62", stav := 1, tacka := 0, verzija := "45/2024", tekstHash := some "5014d8f1884b" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [128]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 240
def druga : Granica := .najvise 128
/-- 9 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 144 = true ∧ druga.dopusta 144 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_5070ad88

namespace H_52ed8c32

/-- H-52ed8c32: Zakon o privrednim društvima, čl. 470 st. 1 ↔ Zakon o upravljanju privrednim društvima koja su u vlasništvu Republike Srbije, čl. 18 st. 3 (% ili više od knjigovodstvene vrednosti ukupne). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-privrednim-drustvima", clan := "470", stav := 1, tacka := 0, verzija := "19/2025", tekstHash := some "bb9db9fbc6ac" }
  druga := { akt := "zakon-o-upravljanju-privrednim-drustvima-koja-su-u-vlasnistvu-republike-srbije", clan := "18", stav := 3, tacka := 0, verzija := "76/2023", tekstHash := some "5f6dab675c95" }
  jedinica := "%"
  vrednostiPrve := [3000]
  vrednostiDruge := [1000]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najmanje 3000
def druga : Granica := .najmanje 1000
/-- 10%: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 1000 = true ∧ prva.dopusta 1000 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_52ed8c32

namespace H_5e2c97ce

/-- H-5e2c97ce: Zakon o državnim službenicima, čl. 55 st. 5 ↔ Pravilnik o popunjavanju izvršilačkih radnih mesta i položaja u Administrativnoj kancelariji Visokog saveta tužilaštva, čl. 5 st. 3 (od dana oglašavanja javnog konkursa u). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-drzavnim-sluzbenicima", clan := "55", stav := 5, tacka := 0, verzija := "80/2026", tekstHash := some "378499e435c8" }
  druga := { akt := "pravilnik-o-popunjavanju-izvrsilackih-radnih-mesta-i-polozaja-u-administrativnoj-kancelari-2024", clan := "5", stav := 3, tacka := 0, verzija := "33/2024", tekstHash := some "204895b64951" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [128]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najmanje 240
def druga : Granica := .najmanje 128
/-- 8 dana: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 128 = true ∧ prva.dopusta 128 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_5e2c97ce

namespace H_61e39ac5

/-- H-61e39ac5: Zakon o radu, čl. 115 st. 1 ↔ Kolektivni ugovor privrednog društva „Službeni glasnik” društvo s ograničenom odgovornošću Beograd, čl. 55 st. 1 (% prosečne zarade u prethodnih 12 meseci). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "115", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "b82e5c64fe90" }
  druga := { akt := "kolektivni-ugovor-privrednog-drustva-sluzbeni-glasnik-drustvo-s-ogranicenom-odgovornoscu-b", clan := "55", stav := 1, tacka := 0, verzija := "40/2026", tekstHash := some "0eecae379c15" }
  jedinica := "%"
  vrednostiPrve := [6500, 10000]
  vrednostiDruge := [7000, 10000]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_61e39ac5

namespace H_62882be5

/-- H-62882be5: Zakon o lekovima i medicinskim sredstvima, čl. 33 st. 5 ↔ Uredba o izdavanju privremene dozvole za lek – vakcine za imunizaciju stanovništva protiv zarazne bolesti COVID-19, čl. 7 st. 3 (od dana prijema potpunog zahteva donosi). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-lekovima-i-medicinskim-sredstvima", clan := "33", stav := 5, tacka := 0, verzija := "113/2017", tekstHash := some "667f667c5cc8" }
  druga := { akt := "uredba-o-izdavanju-privremene-dozvole-za-lek-vakcine-za-imunizaciju-stanovnistva-protiv-za", clan := "7", stav := 3, tacka := 0, verzija := "97/2021", tekstHash := some "655062438991" }
  jedinica := "trajanje"
  vrednostiPrve := [3360]
  vrednostiDruge := [480]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 3360
def druga : Granica := .najvise 480
/-- 31 dan: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 496 = true ∧ druga.dopusta 496 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_62882be5

namespace H_673253da

/-- H-673253da: Zakon o medicinskim sredstvima, čl. 102 st. 1 ↔ Pravilnik o obustavljanju i povlačenju, kao i o tehničkoj proceni medicinskog sredstva na tržištu, čl. 25 st. 2 (od dana podnošenja potpunog zahteva). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-medicinskim-sredstvima", clan := "102", stav := 1, tacka := 0, verzija := "105/2017", tekstHash := some "e99e5825b0e8" }
  druga := { akt := "pravilnik-o-obustavljanju-i-povlacenju-kao-i-o-tehnickoj-proceni-medicinskog-sredstva-na-t", clan := "25", stav := 2, tacka := 0, verzija := "37/2019", tekstHash := some "1f12171038cd" }
  jedinica := "trajanje"
  vrednostiPrve := [480]
  vrednostiDruge := [128, 480]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_673253da

namespace H_67736a67

/-- H-67736a67: Zakon o sredstvima za ishranu bilja i oplemenjivačima zemljišta, čl. 8 st. 5 ↔ Pravilnik o obrascu i sadržini zahteva za upis u Registar distributera i uvoznika sredstava za ishranu bilja i sadržini i načinu vođenja tog registra, čl. 7 st. 2 (od dana nastale promene). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-sredstvima-za-ishranu-bilja-i-oplemenjivacima-zemljista", clan := "8", stav := 5, tacka := 0, verzija := "17/2019", tekstHash := some "146e023c955b" }
  druga := { akt := "pravilnik-o-obrascu-i-sadrzini-zahteva-za-upis-u-registar-distributera-i-uvoznika-sredstav", clan := "7", stav := 2, tacka := 0, verzija := "44/2018", tekstHash := some "559a89e5d4b8" }
  jedinica := "trajanje"
  vrednostiPrve := [480]
  vrednostiDruge := [240]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 480
def druga : Granica := .najvise 240
/-- 16 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 256 = true ∧ druga.dopusta 256 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_67736a67

namespace H_67dcc9c6

/-- H-67dcc9c6: Zakon o kulturi, čl. 64 st. 3 ↔ Pravilnik o bližim uslovima, merilima i kriterijumima, kao i postupku po zahtevima lica za utvrđivanje statusa lica koja samostalno obavljaju umetničku ili drugu delatnost u oblasti kulture, čl. 9 st. 3 (od dana podnošenja zahteva). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-kulturi", clan := "64", stav := 3, tacka := 0, verzija := "76/2023", tekstHash := some "1c2c84a35a79" }
  druga := { akt := "pravilnik-o-blizim-uslovima-merilima-i-kriterijumima-kao-i-postupku-po-zahtevima-lica-za-u", clan := "9", stav := 3, tacka := 0, verzija := "96/2019", tekstHash := some "2f137c1d8bbd" }
  jedinica := "trajanje"
  vrednostiPrve := [128]
  vrednostiDruge := [240]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 128
def druga : Granica := .najvise 240
/-- 9 dana: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 144 = true ∧ prva.dopusta 144 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_67dcc9c6

namespace H_6b69d3b3

/-- H-6b69d3b3: Zakon o prevozu putnika u drumskom saobraćaju, čl. 164 st. 2 ↔ Zakon o prevozu u drumskom saobraćaju, čl. 47 st. 3 (od dana dostavljanja). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-prevozu-putnika-u-drumskom-saobracaju", clan := "164", stav := 2, tacka := 0, verzija := "9/2020", tekstHash := some "263b64deb814" }
  druga := { akt := "zakon-o-prevozu-u-drumskom-saobracaju", clan := "47", stav := 3, tacka := 0, verzija := "68/2015", tekstHash := some "bf2aaa60d63f" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [128]
  pravilo := some .lexPosterior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 240
def druga : Granica := .najvise 128
/-- 9 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 144 = true ∧ druga.dopusta 144 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_6b69d3b3

namespace H_6eda205f

/-- H-6eda205f: Zakon o radu, čl. 116 st. 1 ↔ Poseban kolektivni ugovor za javna i javna komunalna preduzeća čiji je osnivač grad Niš, čl. 50 st. 4 (% prosečne zarade u prethodnih 12 meseci). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "116", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "14068cf7547f" }
  druga := { akt := "poseban-kolektivni-ugovor-za-javna-i-javna-komunalna-preduzeca-ciji-je-osnivac-grad-nis", clan := "50", stav := 4, tacka := 0, verzija := "37/2019", tekstHash := some "99fb2645f428" }
  jedinica := "%"
  vrednostiPrve := [6000]
  vrednostiDruge := [8000]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najmanje 6000
def druga : Granica := .najmanje 8000
/-- 60%: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 6000 = true ∧ druga.dopusta 6000 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_6eda205f

namespace H_6fa7ec05

/-- H-6fa7ec05: Zakon o radu, čl. 115 st. 1 ↔ Poseban kolektivni ugovor za javna preduzeća u komunalnoj delatnosti grada Vranja, čl. 39 st. 2 (% prosečne zarade u prethodnih 12 meseci). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "115", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "b82e5c64fe90" }
  druga := { akt := "poseban-kolektivni-ugovor-za-javna-preduzeca-u-komunalnoj-delatnosti-grada-vranja", clan := "39", stav := 2, tacka := 0, verzija := "65/2024", tekstHash := some "c50567cdbb58" }
  jedinica := "%"
  vrednostiPrve := [6500, 10000]
  vrednostiDruge := [6500]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najmanje 6500
def druga : Granica := .najvise 6500
/-- 64% (bolest ili povreda van rada): druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 6400 = true ∧ prva.dopusta 6400 = false := by decide
end H_6fa7ec05

namespace H_73d2243e

/-- H-73d2243e: Zakon o radu, čl. 178 st. 2 ↔ Pravilnik o radu stručnih službi Inženjerske komore Srbije, čl. 57 st. 2 (pre dana koji je zaposleni naveo). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "178", stav := 2, tacka := 0, verzija := "109/2025", tekstHash := some "860313ce3169" }
  druga := { akt := "pravilnik-o-radu-strucnih-sluzbi-inzenjerske-komore-srbije", clan := "57", stav := 2, tacka := 0, verzija := "120/2025", tekstHash := some "abde93b0b339" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [320]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najmanje 240
def druga : Granica := .tacno 320
/-- 15 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 240 = true ∧ druga.dopusta 240 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_73d2243e

namespace H_757a933f

/-- H-757a933f: Zakon o advokaturi, čl. 49 st. 1 ↔ Statut Advokatske komore Srbije, čl. 157 st. 1 (od njenog nastanka). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-advokaturi", clan := "49", stav := 1, tacka := 0, verzija := "24/2012", tekstHash := some "10e92ac9ef36" }
  druga := { akt := "statut-advokatske-komore-srbije", clan := "157", stav := 1, tacka := 0, verzija := "22/2024", tekstHash := some "f30e0f954dfa" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [128]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 240
def druga : Granica := .najvise 128
/-- 9 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 144 = true ∧ druga.dopusta 144 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_757a933f

namespace H_7d0b90a2

/-- H-7d0b90a2: Zakon o izvozu i uvozu naoružanja i vojne opreme, čl. 7 st. 4 ↔ Pravilnik o načinu vođenja Registra lica ovlašćenih za obavljanje poslova izvoza i uvoza naoružanja i vojne opreme, brokerskih usluga i tehničke pomoći, čl. 6 st. 2 (od dana kada su te promene). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-izvozu-i-uvozu-naoruzanja-i-vojne-opreme", clan := "7", stav := 4, tacka := 0, verzija := "107/2014", tekstHash := some "4c23d17bd6fb" }
  druga := { akt := "pravilnik-o-nacinu-vodjenja-registra-lica-ovlascenih-za-obavljanje-poslova-izvoza-i-uvoza", clan := "6", stav := 2, tacka := 0, verzija := "96/2018", tekstHash := some "313cec8b2c1c" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [80]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 240
def druga : Granica := .najvise 80
/-- 6 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 96 = true ∧ druga.dopusta 96 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_7d0b90a2

namespace H_7da04261

/-- H-7da04261: Zakon o zadrugama, čl. 95 st. 1 ↔ Pravila o zadružnoj reviziji Zadružnog saveza Jugoslavije, čl. 28 st. 1 (od dana prijema izveštaja). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-zadrugama", clan := "95", stav := 1, tacka := 0, verzija := "112/2015", tekstHash := some "06e181b62220" }
  druga := { akt := "pravila-o-zadruznoj-reviziji-zadruznog-saveza-jugoslavije", clan := "28", stav := 1, tacka := 0, verzija := "28/1998", tekstHash := some "e41e1cf2e2d5" }
  jedinica := "trajanje"
  vrednostiPrve := [320]
  vrednostiDruge := [240]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 320
def druga : Granica := .najvise 240
/-- 16 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 256 = true ∧ druga.dopusta 256 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_7da04261

namespace H_81045d06

/-- H-81045d06: Zakon o zadrugama, čl. 95 st. 1 ↔ Pravila o zadružnoj reviziji omladinskih i studentskih zadruga, čl. 28 st. 1 (od dana prijema izveštaja). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-zadrugama", clan := "95", stav := 1, tacka := 0, verzija := "112/2015", tekstHash := some "06e181b62220" }
  druga := { akt := "pravila-o-zadruznoj-reviziji-omladinskih-i-studentskih-zadruga", clan := "28", stav := 1, tacka := 0, verzija := "7/2000", tekstHash := some "e41e1cf2e2d5" }
  jedinica := "trajanje"
  vrednostiPrve := [320]
  vrednostiDruge := [240]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 320
def druga : Granica := .najvise 240
/-- 16 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 256 = true ∧ druga.dopusta 256 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_81045d06

namespace H_817cd30b

/-- H-817cd30b: Zakon o javnim nabavkama, čl. 56 st. 2 ↔ Uredba o javnim nabavkama u oblasti odbrane i bezbednosti, čl. 14 st. 3 (od dana slanja poziva za podnošenje). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnim-nabavkama", clan := "56", stav := 2, tacka := 0, verzija := "92/2023", tekstHash := some "a9c232c62e85" }
  druga := { akt := "uredba-o-javnim-nabavkama-u-oblasti-odbrane-i-bezbednosti", clan := "14", stav := 3, tacka := 0, verzija := "93/2020", tekstHash := some "36e911f2c3c7" }
  jedinica := "trajanje"
  vrednostiPrve := [320, 480]
  vrednostiDruge := [240, 640]
  pravilo := none

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_817cd30b

namespace H_85d24f62

/-- H-85d24f62: Zakon o lekovima i medicinskim sredstvima, čl. 91 st. 4 ↔ Pravilnik o kliničkom ispitivanju lekova koji se upotrebljavaju isključivo u veterinarkoj medicini, čl. 48 st. 5 (od dana kada su zatraženi podaci). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-lekovima-i-medicinskim-sredstvima", clan := "91", stav := 4, tacka := 0, verzija := "113/2017", tekstHash := some "bdc8c6c21c6e" }
  druga := { akt := "pravilnik-o-klinickom-ispitivanju-lekova-koji-se-upotrebljavaju-iskljucivo-u-veterinarkoj", clan := "48", stav := 5, tacka := 0, verzija := "24/2008", tekstHash := some "75b3f80c89c1" }
  jedinica := "trajanje"
  vrednostiPrve := [128]
  vrednostiDruge := [240]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 128
def druga : Granica := .najvise 240
/-- 9 dana: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 144 = true ∧ prva.dopusta 144 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_85d24f62

namespace H_868b5183

/-- H-868b5183: Zakon o javnim nabavkama, čl. 54 st. 2 ↔ Uredba o javnim nabavkama u oblasti odbrane i bezbednosti, čl. 14 st. 10 (od dana slanja poziva za podnošenje). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnim-nabavkama", clan := "54", stav := 2, tacka := 0, verzija := "92/2023", tekstHash := some "eb2d6c7dafd8" }
  druga := { akt := "uredba-o-javnim-nabavkama-u-oblasti-odbrane-i-bezbednosti", clan := "14", stav := 10, tacka := 0, verzija := "93/2020", tekstHash := some "d3b7befdfd55" }
  jedinica := "trajanje"
  vrednostiPrve := [240, 480]
  vrednostiDruge := [160, 240]
  pravilo := none

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_868b5183

namespace H_8a7cc9cb

/-- H-8a7cc9cb: Zakon o komorama zdravstvenih radnika, čl. 27a st. 3 ↔ Statut Lekarske komore Srbije, čl. 166 st. 2 (od dana konstituisanja skupštine komore). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-komorama-zdravstvenih-radnika", clan := "27a", stav := 3, tacka := 0, verzija := "70/2017", tekstHash := some "68cfdd6e8f3c" }
  druga := { akt := "statut-lekarske-komore-srbije", clan := "166", stav := 2, tacka := 0, verzija := "63/2022", tekstHash := some "534051c165cf" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [480]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 240
def druga : Granica := .najvise 480
/-- 16 dana: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 256 = true ∧ prva.dopusta 256 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_8a7cc9cb

namespace H_8be32a6c

/-- H-8be32a6c: Zakon o matičnim knjigama, čl. 48 st. 1 ↔ Zakon o Matičnom registru, čl. 18 st. 1 (od dana rođenja). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-maticnim-knjigama", clan := "48", stav := 1, tacka := 0, verzija := "47/2018", tekstHash := some "ff4b04dd56ca" }
  druga := { akt := "zakon-o-maticnom-registru", clan := "18", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "1e9e11664cac" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [128]
  pravilo := some .lexPosterior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 240
def druga : Granica := .najvise 128
/-- 9 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 144 = true ∧ druga.dopusta 144 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_8be32a6c

namespace H_91d3dfcd

/-- H-91d3dfcd: Zakon o uplati doprinosa za penzijsko i invalidsko osiguranje za pojedine kategorije osiguranika – zaposlenih, čl. 7 st. 1 ↔ Pravilnik o načinu i postupku podnošenja zahteva za uplatu doprinosa za penzijsko i invalidsko osiguranje za sveštenike i verske službenike, čl. 5 st. 1 (od dana podnošenja zahteva). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-uplati-doprinosa-za-penzijsko-i-invalidsko-osiguranje-za-pojedine-kategorije-osigu", clan := "7", stav := 1, tacka := 0, verzija := "85/2005", tekstHash := some "394766bf9612" }
  druga := { akt := "pravilnik-o-nacinu-i-postupku-podnosenja-zahteva-za-uplatu-doprinosa-za-penzijsko-i-invali", clan := "5", stav := 1, tacka := 0, verzija := "92/2005", tekstHash := some "659f71c3d72e" }
  jedinica := "trajanje"
  vrednostiPrve := [5844]
  vrednostiDruge := [960]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 5844
def druga : Granica := .najvise 960
/-- 61 dan: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 976 = true ∧ druga.dopusta 976 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_91d3dfcd

namespace H_9d05d9bb

/-- H-9d05d9bb: Zakon o eksproprijaciji, čl. 36 st. 3 ↔ Zakon o utvrđivanju javnog interesa i posebnim postupcima eksproprijacije i pribavljanja dokumentacije radi realizacije izgradnje magistralnog gasovoda granica Bugarske – granica Mađarske, čl. 9 st. 3 (od pravosnažnosti odluke o naknadi). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-eksproprijaciji", clan := "36", stav := 3, tacka := 0, verzija := "106/2016", tekstHash := some "2412408be088" }
  druga := { akt := "zakon-o-utvrdjivanju-javnog-interesa-i-posebnim-postupcima-eksproprijacije-i-pribavljanja-2013", clan := "9", stav := 3, tacka := 0, verzija := "95/2018", tekstHash := some "155e87566c7a" }
  jedinica := "trajanje"
  vrednostiPrve := [17532]
  vrednostiDruge := [29220]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 17532
def druga : Granica := .najvise 29220
/-- 4 godine: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 23376 = true ∧ prva.dopusta 23376 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_9d05d9bb

namespace H_a5db67dc

/-- H-a5db67dc: Zakon o javnim nabavkama, čl. 54 st. 2 ↔ Uredba o javnim nabavkama u oblasti odbrane i bezbednosti, čl. 14 st. 7 (od dana slanja poziva za podnošenje). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnim-nabavkama", clan := "54", stav := 2, tacka := 0, verzija := "92/2023", tekstHash := some "eb2d6c7dafd8" }
  druga := { akt := "uredba-o-javnim-nabavkama-u-oblasti-odbrane-i-bezbednosti", clan := "14", stav := 7, tacka := 0, verzija := "93/2020", tekstHash := some "800ae619db9f" }
  jedinica := "trajanje"
  vrednostiPrve := [240, 480]
  vrednostiDruge := [160, 240]
  pravilo := none

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_a5db67dc

namespace H_a67750cc

/-- H-a67750cc: Zakon o radu, čl. 108 st. 1 ↔ Poseban  kolektivni ugovor za javna komunalna preduzeća i druga javna preduzeća grada Novog Sada, čl. 33 st. 1 (% od osnovice). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "108", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "e5fb16053305" }
  druga := { akt := "poseban-kolektivni-ugovor-za-javna-komunalna-preduzeca-i-druga-javna-preduzeca-grada-novog", clan := "33", stav := 1, tacka := 0, verzija := "113/2025", tekstHash := some "ee2958bd5207" }
  jedinica := "%"
  vrednostiPrve := [40, 2600, 11000]
  vrednostiDruge := [50]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_a67750cc

namespace H_a6e7ef08

/-- H-a6e7ef08: Zakon o javnim nabavkama, čl. 55 st. 6 ↔ Uredba o javnim nabavkama u oblasti odbrane i bezbednosti, čl. 14 st. 6 (od dana slanja na objavljivanje javnog). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnim-nabavkama", clan := "55", stav := 6, tacka := 0, verzija := "92/2023", tekstHash := some "bd3398379bec" }
  druga := { akt := "uredba-o-javnim-nabavkama-u-oblasti-odbrane-i-bezbednosti", clan := "14", stav := 6, tacka := 0, verzija := "93/2020", tekstHash := some "de6587fb6b9b" }
  jedinica := "trajanje"
  vrednostiPrve := [320, 480]
  vrednostiDruge := [160, 240]
  pravilo := none

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_a6e7ef08

namespace H_a7aeec9a

/-- H-a7aeec9a: Zakon o kulturi, čl. 65 st. 1 ↔ Pravilnik o bližim uslovima, merilima i kriterijumima, kao i postupku po zahtevima lica za utvrđivanje statusa lica koja samostalno obavljaju umetničku ili drugu delatnost u oblasti kulture, čl. 11 st. 1 (od dana nastanka promene). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-kulturi", clan := "65", stav := 1, tacka := 0, verzija := "76/2023", tekstHash := some "8d38189ae232" }
  druga := { akt := "pravilnik-o-blizim-uslovima-merilima-i-kriterijumima-kao-i-postupku-po-zahtevima-lica-za-u", clan := "11", stav := 1, tacka := 0, verzija := "96/2019", tekstHash := some "6bfe9a4218d7" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [48]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 240
def druga : Granica := .najvise 48
/-- 4 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 64 = true ∧ druga.dopusta 64 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_a7aeec9a

namespace H_ab4aa88d

/-- H-ab4aa88d: Zakon o radu, čl. 115 st. 1 ↔ Poseban kolektivni ugovor za javna i javno komunalna preduzeća grada Subotice, čl. 56 st. 1 (% prosečne zarade u prethodnih 12 meseci). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "115", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "b82e5c64fe90" }
  druga := { akt := "poseban-kolektivni-ugovor-za-javna-i-javno-komunalna-preduzeca-grada-subotice", clan := "56", stav := 1, tacka := 0, verzija := "127/2021", tekstHash := some "be81c58dfd8b" }
  jedinica := "%"
  vrednostiPrve := [6500, 10000]
  vrednostiDruge := [7500, 10000]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_ab4aa88d

namespace H_bb5be67b

/-- H-bb5be67b: Zakon o radu, čl. 108 st. 1 ↔ Poseban kolektivni ugovor za javna preduzeća u komunalnoj i stambenoj delatnosti grada Beograda, čl. 19 st. 1 (% od osnovice). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "108", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "e5fb16053305" }
  druga := { akt := "poseban-kolektivni-ugovor-za-javna-preduzeca-u-komunalnoj-i-stambenoj-delatnosti-grada-beo", clan := "19", stav := 1, tacka := 0, verzija := "102/2024", tekstHash := some "c11d2283f953" }
  jedinica := "%"
  vrednostiPrve := [40, 2600, 11000]
  vrednostiDruge := [50]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_bb5be67b

namespace H_bb9744c4

/-- H-bb9744c4: Zakon o radu, čl. 115 st. 1 ↔ Pravilnik o radu stručnih službi Inženjerske komore Srbije, čl. 38 st. 2 (% prosečne zarade u prethodnih 12 meseci). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "115", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "b82e5c64fe90" }
  druga := { akt := "pravilnik-o-radu-strucnih-sluzbi-inzenjerske-komore-srbije", clan := "38", stav := 2, tacka := 0, verzija := "120/2025", tekstHash := some "df018a9d1331" }
  jedinica := "%"
  vrednostiPrve := [6500, 10000]
  vrednostiDruge := [8000]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_bb9744c4

namespace H_bd39e52b

/-- H-bd39e52b: Zakon o zadrugama, čl. 95 st. 1 ↔ Pravila o zadružnoj reviziji stambenih zadruga, čl. 28 st. 1 (od dana prijema izveštaja). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-zadrugama", clan := "95", stav := 1, tacka := 0, verzija := "112/2015", tekstHash := some "06e181b62220" }
  druga := { akt := "pravila-o-zadruznoj-reviziji-stambenih-zadruga", clan := "28", stav := 1, tacka := 0, verzija := "26/1998", tekstHash := some "e41e1cf2e2d5" }
  jedinica := "trajanje"
  vrednostiPrve := [320]
  vrednostiDruge := [240]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 320
def druga : Granica := .najvise 240
/-- 16 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 256 = true ∧ druga.dopusta 256 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_bd39e52b

namespace H_c569af6f

/-- H-c569af6f: Zakon o radu, čl. 75 st. 4 ↔ Poseban kolektivni ugovor za delatnosti poljoprivrede, prehrambene, duvanske industrije i vodoprivrede Srbije, čl. 25 st. 3 (radnih dana pre dana određenog za korišćenje godišnjeg). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "75", stav := 4, tacka := 0, verzija := "109/2025", tekstHash := some "b14e3b3c2fc9" }
  druga := { akt := "poseban-kolektivni-ugovor-za-delatnosti-poljoprivrede-prehrambene-duvanske-industrije-i-vo", clan := "25", stav := 3, tacka := 0, verzija := "76/2016", tekstHash := some "747033020b1c" }
  jedinica := "radni dan"
  vrednostiPrve := [500]
  vrednostiDruge := [700]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 500
def druga : Granica := .najvise 700
/-- 6 radnih dana: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 600 = true ∧ prva.dopusta 600 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_c569af6f

namespace H_ca99e0ac

/-- H-ca99e0ac: Zakon o radu, čl. 115 st. 1 ↔ Poseban kolektivni ugovor za javna i javna komunalna preduzeća čiji je osnivač grad Niš, čl. 50 st. 1 (% prosečne zarade u prethodnih 12 meseci). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "115", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "b82e5c64fe90" }
  druga := { akt := "poseban-kolektivni-ugovor-za-javna-i-javna-komunalna-preduzeca-ciji-je-osnivac-grad-nis", clan := "50", stav := 1, tacka := 0, verzija := "37/2019", tekstHash := some "b7078bc61fcb" }
  jedinica := "%"
  vrednostiPrve := [6500, 10000]
  vrednostiDruge := [7000]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_ca99e0ac

namespace H_cd01b6ba

/-- H-cd01b6ba: Zakon o radu, čl. 115 st. 1 ↔ Poseban kolektivni ugovor za javna preduzeća u komunalnoj delatnosti grada Požarevca, čl. 72 st. 1 (% prosečne zarade u prethodnih 12 meseci). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "115", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "b82e5c64fe90" }
  druga := { akt := "poseban-kolektivni-ugovor-za-javna-preduzeca-u-komunalnoj-delatnosti-grada-pozarevca", clan := "72", stav := 1, tacka := 0, verzija := "69/2015", tekstHash := some "d9fd0e1dbe6a" }
  jedinica := "%"
  vrednostiPrve := [6500, 10000]
  vrednostiDruge := [7000]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_cd01b6ba

namespace H_d0d2cf08

/-- H-d0d2cf08: Zakon o državnim službenicima, čl. 55 st. 5 ↔ Pravilnik o popunjavanju radnih mesta u Službi Poverenika za informacije od javnog značaja i zaštitu podataka o ličnosti, čl. 3 st. 6 (od dana oglašavanja javnog konkursa u). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-drzavnim-sluzbenicima", clan := "55", stav := 5, tacka := 0, verzija := "80/2026", tekstHash := some "378499e435c8" }
  druga := { akt := "pravilnik-o-popunjavanju-radnih-mesta-u-sluzbi-poverenika-za-informacije-od-javnog-znacaja", clan := "3", stav := 6, tacka := 0, verzija := "99/2021", tekstHash := some "c1fff9538a7c" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [128]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najmanje 240
def druga : Granica := .najmanje 128
/-- 8 dana: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 128 = true ∧ prva.dopusta 128 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_d0d2cf08

namespace H_d305d723

/-- H-d305d723: Zakon o planiranju i izgradnji, čl. 50 st. 1 ↔ Zakon o posebnim postupcima radi realizacije međunarodne specijalizovane izložbe EXPO BELGRADE 2027, čl. 4 st. 2 (od dana oglašavanja). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-planiranju-i-izgradnji", clan := "50", stav := 1, tacka := 0, verzija := "80/2026", tekstHash := some "980d57058587" }
  druga := { akt := "zakon-o-posebnim-postupcima-radi-realizacije-medjunarodne-specijalizovane-izlozbe-expo-bel", clan := "4", stav := 2, tacka := 0, verzija := "91/2025", tekstHash := some "a908211c74a7" }
  jedinica := "trajanje"
  vrednostiPrve := [480]
  vrednostiDruge := [240]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_d305d723

namespace H_df7ea8e5

/-- H-df7ea8e5: Zakon o radu, čl. 119 st. 2 ↔ Pravilnik o radu Agencije za upravljanje lukama, čl. 42 st. 2 (života da obezbedi poklon za božić). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-radu", clan := "119", stav := 2, tacka := 0, verzija := "109/2025", tekstHash := some "b4a743f620d4" }
  druga := { akt := "pravilnik-o-radu-agencije-za-upravljanje-lukama", clan := "42", stav := 2, tacka := 0, verzija := "69/2023", tekstHash := some "1515495dfaca" }
  jedinica := "trajanje"
  vrednostiPrve := [87660]
  vrednostiDruge := [70128]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 87660
def druga : Granica := .najvise 70128
/-- 13 godina: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 75972 = true ∧ druga.dopusta 75972 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_df7ea8e5

namespace H_e007b2e5

/-- H-e007b2e5: Zakon o glavnom gradu, čl. 14 st. 2 ↔ Zakon o lokalnoj samoupravi, čl. 34 st. 2 (od dana podnošenja zahteva). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-glavnom-gradu", clan := "14", stav := 2, tacka := 0, verzija := "111/2021", tekstHash := some "b5e10bd0ab81" }
  druga := { akt := "zakon-o-lokalnoj-samoupravi", clan := "34", stav := 2, tacka := 0, verzija := "111/2021", tekstHash := some "8f6ef94cc96f" }
  jedinica := "trajanje"
  vrednostiPrve := [80, 240]
  vrednostiDruge := [112, 240]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_e007b2e5

namespace H_e1a115f8

/-- H-e1a115f8: Zakon o akcizama, čl. 10 st. 15 ↔ Pravilnik o načinu obračunavanja i plaćanja akcize, vrsti, sadržini i načinu vođenja evidencija, dostavljanja podataka i podnošenja poreske prijave, čl. 5 st. 5 (% minimalne akcize na 1). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-akcizama", clan := "10", stav := 15, tacka := 0, verzija := "80/2026", tekstHash := some "1b4534bbe609" }
  druga := { akt := "pravilnik-o-nacinu-obracunavanja-i-placanja-akcize-vrsti-sadrzini-i-nacinu-vodjenja-eviden", clan := "5", stav := 5, tacka := 0, verzija := "69/2026", tekstHash := some "dd7f8e2678d5" }
  jedinica := "%"
  vrednostiPrve := [11000, 12000, 13000, 14000, 15000]
  vrednostiDruge := [10000]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .izmedju 11000 15000
def druga : Granica := .tacno 10000
/-- 100% (stope od 2026. godine): druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 10000 = true ∧ prva.dopusta 10000 = false := by decide
theorem nespojivo : ∀ x, ¬ (prva.dopusta x = true ∧ druga.dopusta x = true) :=
  Granica.nespojive_tacna (by decide)
end H_e1a115f8

namespace H_e29da997

/-- H-e29da997: Zakon o privrednim prestupima, čl. 118 st. 1 ↔ Zakonik o krivičnom postupku, čl. 432 st. 1 (od dana dostavljanja prepisa presude). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-privrednim-prestupima", clan := "118", stav := 1, tacka := 0, verzija := "101/2005", tekstHash := some "483656ad334e" }
  druga := { akt := "zakonik-o-krivicnom-postupku", clan := "432", stav := 1, tacka := 0, verzija := "62/2021", tekstHash := some "329e8d47e646" }
  jedinica := "trajanje"
  vrednostiPrve := [128]
  vrednostiDruge := [240]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 128
def druga : Granica := .najvise 240
/-- 9 dana: druga odredba dopušta, prva ne. -/
theorem primer : druga.dopusta 144 = true ∧ prva.dopusta 144 = false := by decide
theorem uklopljeno : ∀ x, prva.dopusta x = true → druga.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_e29da997

namespace H_e9449489

/-- H-e9449489: Zakon o komorama zdravstvenih radnika, čl. 27a st. 4 ↔ Statut Komore medicinskih sestara i zdravstvenih tehničara Srbije (prečišćen tekst), čl. 150 st. 2 (od dana konstituisanja skupštine komore). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-komorama-zdravstvenih-radnika", clan := "27a", stav := 4, tacka := 0, verzija := "70/2017", tekstHash := some "1d48c751a331" }
  druga := { akt := "statut-komore-medicinskih-sestara-i-zdravstvenih-tehnicara-srbije-preciscen-tekst", clan := "150", stav := 2, tacka := 0, verzija := "13/2025", tekstHash := some "c658c689be8e" }
  jedinica := "trajanje"
  vrednostiPrve := [1440]
  vrednostiDruge := [960]
  pravilo := some .lexSuperior

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 1440
def druga : Granica := .najvise 960
/-- 61 dan: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 976 = true ∧ druga.dopusta 976 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_e9449489

namespace H_f0c5fdfb

/-- H-f0c5fdfb: Zakon o javnim nabavkama, čl. 56 st. 2 ↔ Uredba o javnim nabavkama u oblasti odbrane i bezbednosti, čl. 14 st. 7 (od dana slanja poziva za podnošenje). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-javnim-nabavkama", clan := "56", stav := 2, tacka := 0, verzija := "92/2023", tekstHash := some "a9c232c62e85" }
  druga := { akt := "uredba-o-javnim-nabavkama-u-oblasti-odbrane-i-bezbednosti", clan := "14", stav := 7, tacka := 0, verzija := "93/2020", tekstHash := some "800ae619db9f" }
  jedinica := "trajanje"
  vrednostiPrve := [320, 480]
  vrednostiDruge := [160, 240]
  pravilo := none

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_f0c5fdfb

namespace H_f90a09d3

/-- H-f90a09d3: Zakon o bezbednosti i zdravlju na radu, čl. 98 st. 2 ↔ Zakon o radu, čl. 272 st. 1 (od dana dostavljanja rešenja). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-bezbednosti-i-zdravlju-na-radu", clan := "98", stav := 2, tacka := 0, verzija := "35/2023", tekstHash := some "c59c57c5b2d6" }
  druga := { akt := "zakon-o-radu", clan := "272", stav := 1, tacka := 0, verzija := "109/2025", tekstHash := some "dab105c88dca" }
  jedinica := "trajanje"
  vrednostiPrve := [240]
  vrednostiDruge := [128]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
def prva : Granica := .najvise 240
def druga : Granica := .najvise 128
/-- 9 dana: prva odredba dopušta, druga ne. -/
theorem primer : prva.dopusta 144 = true ∧ druga.dopusta 144 = false := by decide
theorem uklopljeno : ∀ x, druga.dopusta x = true → prva.dopusta x = true :=
  Granica.uklopljena_tacna (by decide)
end H_f90a09d3

namespace H_fcced134

/-- H-fcced134: Carinski zakon, čl. 17 st. 6 ↔ Uredba o uslovima i načinu za primenu mera za zaštitu prava intelektualne svojine na granici, čl. 7 st. 1 (od dana prihvatanja zahteva). -/
def par : BrojcaniPar where
  prva := { akt := "carinski-zakon", clan := "17", stav := 6, tacka := 0, verzija := "138/2022", tekstHash := some "e76ea13ba3d6" }
  druga := { akt := "uredba-o-uslovima-i-nacinu-za-primenu-mera-za-zastitu-prava-intelektualne-svojine-na-grani", clan := "7", stav := 1, tacka := 0, verzija := "144/2022", tekstHash := some "b21fe590ccce" }
  jedinica := "trajanje"
  vrednostiPrve := [1920]
  vrednostiDruge := [480]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_fcced134

/-- Svi brojčani parovi, za izvoz i proveru. -/
def svi : List BrojcaniPar := [H_0223ed90.par, H_05fe7ba8.par, H_0ef34d6e.par, H_1164f568.par, H_12a83572.par, H_14c24b94.par, H_22d42058.par, H_2d105563.par, H_35c27680.par, H_35dd92b7.par, H_36323b3e.par, H_3e71ad33.par, H_3f60db52.par, H_42b20b1a.par, H_461e2af5.par, H_466172d1.par, H_49a747a9.par, H_5070ad88.par, H_52ed8c32.par, H_5e2c97ce.par, H_61e39ac5.par, H_62882be5.par, H_673253da.par, H_67736a67.par, H_67dcc9c6.par, H_6b69d3b3.par, H_6eda205f.par, H_6fa7ec05.par, H_73d2243e.par, H_757a933f.par, H_7d0b90a2.par, H_7da04261.par, H_81045d06.par, H_817cd30b.par, H_85d24f62.par, H_868b5183.par, H_8a7cc9cb.par, H_8be32a6c.par, H_91d3dfcd.par, H_9d05d9bb.par, H_a5db67dc.par, H_a67750cc.par, H_a6e7ef08.par, H_a7aeec9a.par, H_ab4aa88d.par, H_bb5be67b.par, H_bb9744c4.par, H_bd39e52b.par, H_c569af6f.par, H_ca99e0ac.par, H_cd01b6ba.par, H_d0d2cf08.par, H_d305d723.par, H_df7ea8e5.par, H_e007b2e5.par, H_e1a115f8.par, H_e29da997.par, H_e9449489.par, H_f0c5fdfb.par, H_f90a09d3.par, H_fcced134.par]

end SerbianLaw.Kolizije.Brojcani
