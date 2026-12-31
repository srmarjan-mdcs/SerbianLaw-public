-- GENERISANO: python3 alati/lean_nadleznosti.py (ne menjati ručno)
import SerbianLaw.Osnove.Granica

/-!
# Nadležnosti: ko odlučuje po zakonu, a ko po podzakonskom aktu

Radnja i organi su izdvojeni iz teksta odredaba. `nespojivo` dokazuje da nijedan organ nije ovlašćen po
obe odredbe. Da navedeni organi nisu delovi istog tela je LLM ocena (`kolizije/ocene-llm.json`), ne dokaz.
-/

namespace SerbianLaw.Kolizije.Nadleznosti

open SerbianLaw

namespace H_043bb434

/-- Zakon o pravu na besplatne akcije i novčanu naknadu koju građani ostvaruju u postupku privatizacije, čl. 5 st. 1. -/
def refPrve : Referenca := { akt := "zakon-o-pravu-na-besplatne-akcije-i-novcanu-naknadu-koju-gradjani-ostvaruju-u-postupku-pri", clan := "5", stav := 1, tacka := 0, verzija := "19/2025", tekstHash := some "a24f715a420f" }
/-- Uredba o postupku i načinu evidencije građana koji imaju pravo na novčanu naknadu i na prenos akcija bez naknade, čl. 3 st. 1. -/
def refDruge : Referenca := { akt := "uredba-o-postupku-i-nacinu-evidencije-gradjana-koji-imaju-pravo-na-novcanu-naknadu-i-na-pr", clan := "3", stav := 1, tacka := 0, verzija := "31/2008", tekstHash := some "739916324ead" }
def prva : Nadleznost := { radnja := "vodi", organi := ["ministar"] }
def druga : Nadleznost := { radnja := "vodi", organi := ["agencija"] }

theorem nespojivo : ∀ o, ¬ (prva.ovlascen o = true ∧ druga.ovlascen o = true) :=
  Nadleznost.nespojive_tacna (by decide)
end H_043bb434

namespace H_0e84aa0a

/-- Zakon o javnim preduzećima, čl. 22 st. 3. -/
def refPrve : Referenca := { akt := "zakon-o-javnim-preduzecima", clan := "22", stav := 3, tacka := 0, verzija := "88/2019", tekstHash := some "8439df4ea0c4" }
/-- Odluka o osnivanju Javnog preduzeća za vodosnabdevanje i za proizvodnju i distribuciju električne energije na području opštine Zubin Potok, čl. tac-7 st. 4. -/
def refDruge : Referenca := { akt := "odluka-o-osnivanju-javnog-preduzeca-za-vodosnabdevanje-i-za-proizvodnju-i-distribuciju-ele", clan := "tac-7", stav := 4, tacka := 0, verzija := "13/2002", tekstHash := some "b580d9e04889" }
def prva : Nadleznost := { radnja := "donosi", organi := ["nadzorni odbor"] }
def druga : Nadleznost := { radnja := "donosi", organi := ["upravni odbor"] }

theorem nespojivo : ∀ o, ¬ (prva.ovlascen o = true ∧ druga.ovlascen o = true) :=
  Nadleznost.nespojive_tacna (by decide)
end H_0e84aa0a

namespace H_2b20b900

/-- Zakon o javnim medijskim servisima, čl. 29 st. 2. -/
def refPrve : Referenca := { akt := "zakon-o-javnim-medijskim-servisima", clan := "29", stav := 2, tacka := 0, verzija := "80/2026", tekstHash := some "575762dc7de1" }
/-- Statut Javne medijske ustanove „Radio-televizija Vojvodine”, čl. 30 st. 1. -/
def refDruge : Referenca := { akt := "statut-javne-medijske-ustanove-radio-televizija-vojvodine", clan := "30", stav := 1, tacka := 0, verzija := "95/2021", tekstHash := some "55c287ac2a46" }
def prva : Nadleznost := { radnja := "bira", organi := ["odbor"] }
def druga : Nadleznost := { radnja := "bira", organi := ["upravni odbor"] }

theorem nespojivo : ∀ o, ¬ (prva.ovlascen o = true ∧ druga.ovlascen o = true) :=
  Nadleznost.nespojive_tacna (by decide)
end H_2b20b900

namespace H_78c398f6

/-- Zakon o izvršenju krivičnih sankcija, čl. 258a st. 5. -/
def refPrve : Referenca := { akt := "zakon-o-izvrsenju-krivicnih-sankcija", clan := "258a", stav := 5, tacka := 0, verzija := "35/2019", tekstHash := some "c23b5971c8b0" }
/-- Pravilnik o stručnom usavršavanju, obuci, ispitima i programima kao i načinu polaganja stručnog ispita za pripravničku obuku i stručni ispit u Upravi za izvršenje krivičnih sankcija i sadržaj i vođenje evidencija o stručnim ispitima i stručnom usavršavanju, čl. 17 st. 1. -/
def refDruge : Referenca := { akt := "pravilnik-o-strucnom-usavrsavanju-obuci-ispitima-i-programima-kao-i-nacinu-polaganja-struc", clan := "17", stav := 1, tacka := 0, verzija := "56/2023", tekstHash := some "3d7488a577d4" }
def prva : Nadleznost := { radnja := "obrazuje", organi := ["direktor"] }
def druga : Nadleznost := { radnja := "obrazuje", organi := ["ministar"] }

theorem nespojivo : ∀ o, ¬ (prva.ovlascen o = true ∧ druga.ovlascen o = true) :=
  Nadleznost.nespojive_tacna (by decide)
end H_78c398f6

namespace H_b1d994ff

/-- Zakon o visokom obrazovanju, čl. 23a st. 6. -/
def refPrve : Referenca := { akt := "zakon-o-visokom-obrazovanju", clan := "23a", stav := 6, tacka := 0, verzija := "19/2025", tekstHash := some "606f2e987362" }
/-- Pravilnik o standardima i postupku za akreditaciju studijskih programa, čl. 13 st. 2. -/
def refDruge : Referenca := { akt := "pravilnik-o-standardima-i-postupku-za-akreditaciju-studijskih-programa-2019", clan := "13", stav := 2, tacka := 0, verzija := "102/2023", tekstHash := some "64b9c75ccddb" }
def prva : Nadleznost := { radnja := "imenuje", organi := ["komisija"] }
def druga : Nadleznost := { radnja := "imenuje", organi := ["savet"] }

theorem nespojivo : ∀ o, ¬ (prva.ovlascen o = true ∧ druga.ovlascen o = true) :=
  Nadleznost.nespojive_tacna (by decide)
end H_b1d994ff

namespace H_c907370e

/-- Zakon o javnim medijskim servisima, čl. 29 st. 1. -/
def refPrve : Referenca := { akt := "zakon-o-javnim-medijskim-servisima", clan := "29", stav := 1, tacka := 0, verzija := "80/2026", tekstHash := some "160d8c019b3c" }
/-- Statut Javne medijske ustanove „Radio-televizija Srbije”, čl. 49 st. 2. -/
def refDruge : Referenca := { akt := "statut-javne-medijske-ustanove-radio-televizija-srbije", clan := "49", stav := 2, tacka := 0, verzija := "54/2018", tekstHash := some "539073fd009b" }
def prva : Nadleznost := { radnja := "bira", organi := ["odbor"] }
def druga : Nadleznost := { radnja := "bira", organi := ["upravni odbor"] }

theorem nespojivo : ∀ o, ¬ (prva.ovlascen o = true ∧ druga.ovlascen o = true) :=
  Nadleznost.nespojive_tacna (by decide)
end H_c907370e

end SerbianLaw.Kolizije.Nadleznosti
