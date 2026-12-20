-- GENERISANO: python3 alati/lean_brojcani.py (ne menjati ručno)
import SerbianLaw.Osnove.Akt
import SerbianLaw.Osnove.Kolizija

/-!
# Brojčani kandidati kolizija

Za svaki par odredbi sa istom veličinom u istom kontekstu (rok, prag, iznos) Lean proverava
da se izdvojene vrednosti razlikuju (`razlicito`, dokaz `decide`). Trajanje je u 1/16 dana
(mesec = 487/16 dana, godina = 5844/16), ostale veličine u stotim delovima jedinice.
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

namespace H_00a23b33

/-- H-00a23b33: Zakon o Ustavnom sudu, čl. 99 st. 1 ↔ Zakon o Visokom savetu sudstva, čl. 57 st. 1 (od dana dostavljanja odluke). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-ustavnom-sudu", clan := "99", stav := 1, tacka := 0, verzija := "63/2026", tekstHash := some "03913b2bd4cd" }
  druga := { akt := "zakon-o-visokom-savetu-sudstva", clan := "57", stav := 1, tacka := 0, verzija := "10/2023", tekstHash := some "10261f6713ed" }
  jedinica := "trajanje"
  vrednostiPrve := [480]
  vrednostiDruge := [240]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_00a23b33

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
end H_0ef34d6e

namespace H_2fb2d89c

/-- H-2fb2d89c: Zakon o patentima, čl. 49 st. 2 ↔ Zakon o pravnoj zaštiti industrijskog dizajna, čl. 54 st. 2 (od dana prijema poziva). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-patentima", clan := "49", stav := 2, tacka := 0, verzija := "123/2021", tekstHash := some "68a447103db6" }
  druga := { akt := "zakon-o-pravnoj-zastiti-industrijskog-dizajna", clan := "54", stav := 2, tacka := 0, verzija := "44/2018", tekstHash := some "c7894f683f3f" }
  jedinica := "trajanje"
  vrednostiPrve := [974]
  vrednostiDruge := [480]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_2fb2d89c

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
end H_35dd92b7

namespace H_499d7544

/-- H-499d7544: Zakon o Ustavnom sudu, čl. 99 st. 1 ↔ Zakon o Visokom savetu tužilaštva, čl. 57 st. 1 (od dana dostavljanja odluke). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-ustavnom-sudu", clan := "99", stav := 1, tacka := 0, verzija := "63/2026", tekstHash := some "03913b2bd4cd" }
  druga := { akt := "zakon-o-visokom-savetu-tuzilastva", clan := "57", stav := 1, tacka := 0, verzija := "56/2026", tekstHash := some "5ce116d99544" }
  jedinica := "trajanje"
  vrednostiPrve := [480]
  vrednostiDruge := [240]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_499d7544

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
end H_52ed8c32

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
end H_6b69d3b3

namespace H_70855387

/-- H-70855387: Zakon o carinskoj službi, čl. 98 st. 2 ↔ Zakon o državnim službenicima, čl. 119 st. 2 (od izrečene disciplinske kazne za težu). -/
def par : BrojcaniPar where
  prva := { akt := "zakon-o-carinskoj-sluzbi", clan := "98", stav := 2, tacka := 0, verzija := "35/2026", tekstHash := some "920ae4979697" }
  druga := { akt := "zakon-o-drzavnim-sluzbenicima", clan := "119", stav := 2, tacka := 0, verzija := "80/2026", tekstHash := some "73171ef3466e" }
  jedinica := "trajanje"
  vrednostiPrve := [23376]
  vrednostiDruge := [11688, 23376]
  pravilo := some .lexSpecialis

theorem razlicito : par.vrednostiPrve ≠ par.vrednostiDruge := by decide
end H_70855387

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
end H_8be32a6c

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
end H_9d05d9bb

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
end H_e29da997

/-- Svi brojčani parovi, za izvoz i proveru. -/
def svi : List BrojcaniPar := [H_00a23b33.par, H_0223ed90.par, H_05fe7ba8.par, H_0ef34d6e.par, H_2fb2d89c.par, H_35dd92b7.par, H_499d7544.par, H_52ed8c32.par, H_6b69d3b3.par, H_70855387.par, H_8be32a6c.par, H_9d05d9bb.par, H_d305d723.par, H_e007b2e5.par, H_e29da997.par]

end SerbianLaw.Kolizije.Brojcani
