import SerbianLaw.Izbori.Rokovi

/-!
# Šablon za lokalnu proveru predloga zakona u Lean 4

Ovaj fajl ostaje isključivo na vašem računaru (pogodno i za neobjavljene nacrte).
Uvozi postojeće definicije iz biblioteke `SerbianLaw` i proverava da li predložena
odredba poštuje ustavne ili zakonske granice.

Pokretanje:
    lake build

Ako postoji kolizija, Lean odbija kompilaciju ili potvrđuje konkretan kontraprimer.
-/

namespace Predlog

open SerbianLaw.Izbori.Rokovi

/-- Primer 1: Predlog novog roka za dan glasanja (između 35. i 55. dana). -/
def predlozeniDanGlasanja (d : Nat) : Bool :=
  35 ≤ d && d ≤ 55

/-- **Dokaz saglasnosti:** svaki dan glasanja koji predlog dopušta je u ustavnom
roku od 60 dana (Ustav RS, čl. 101 st. 1 i čl. 109 st. 6). -/
theorem predlog_saglasan_sa_ustavom (d : Nat) (h : predlozeniDanGlasanja d = true) :
    d ≤ ustavniRok := by
  simp [predlozeniDanGlasanja] at h
  simp [ustavniRok]
  omega

/-- Primer 2: Predlog koji dopušta glasanje do 70. dana krši ustavni rok.
Lean formalno potvrđuje postojanje kontraprimera (dan 61). -/
def neuskladjeniDanGlasanja (d : Nat) : Bool :=
  30 ≤ d && d ≤ 70

theorem neuskladjeni_predlog_ima_kontraprimer :
    ∃ d, neuskladjeniDanGlasanja d = true ∧ ustavniRok < d := by
  refine ⟨61, ?_, ?_⟩
  · decide
  · simp [ustavniRok]

-- Provera da dokazi ne koriste `sorry` ni skrivene aksiome:
#print axioms predlog_saglasan_sa_ustavom
#print axioms neuskladjeni_predlog_ima_kontraprimer

end Predlog
