import SerbianLaw.Osnove.Akt

/-!
# Granice i nadležnosti: šta odredba dopušta

Rok, procenat ili iznos iz odredbe retko je samo broj: „u roku od 15 dana“ je gornja granica, „ne može
biti kraći od 15 dana“ donja, a „u visini od 100%“ tačna vrednost. `Granica` opisuje skup vrednosti
koje odredba dopušta, pa se dve odredbe porede po tome **šta dopuštaju**, a ne po tome da li je broj isti:

* `uklopljena a b`: sve što dopušta `a` dopušta i `b` (kolektivni ugovor sa „najmanje 80%“ prema
  zakonskih „najmanje 60%“);
* `nespojive a b`: nijedna vrednost ne zadovoljava obe odredbe.

Za obe provere je dokazano da su tačne i potpune (`uklopljena_iff`, `nespojive_iff`).
`Nadleznost` isto radi za organe: ko sme da preduzme radnju.

Lean ovde dokazuje odnos dva skupa. Da li je taj odnos kolizija (uža norma nekad skraćuje pravo, a nekad
štiti slabiju stranu) je pravna ocena i nije deo dokaza.
-/

namespace SerbianLaw

/-- Vrednosti koje odredba dopušta: od `donja` do `gornja` (obe uključene; `none` = bez gornje granice). -/
structure Granica where
  donja : Nat := 0
  gornja : Option Nat := none
  deriving DecidableEq, Repr

namespace Granica

/-- „najmanje n“, „ne može biti kraći od n“. -/
def najmanje (n : Nat) : Granica := { donja := n }
/-- „u roku od n“, „do n“, „najviše n“. -/
def najvise (n : Nat) : Granica := { gornja := some n }
/-- „u visini od n“. -/
def tacno (n : Nat) : Granica := { donja := n, gornja := some n }
/-- Od `a` do `b`. -/
def izmedju (a b : Nat) : Granica := { donja := a, gornja := some b }

/-- Da li odredba dopušta vrednost `x`. -/
def dopusta (g : Granica) (x : Nat) : Bool :=
  g.donja ≤ x && match g.gornja with
    | none => true
    | some n => x ≤ n

/-- Odredba dopušta bar jednu vrednost. -/
def neprazna (g : Granica) : Bool :=
  match g.gornja with
  | none => true
  | some n => g.donja ≤ n

/-- Sve što dopušta `a` dopušta i `b`. -/
def uklopljena (a b : Granica) : Bool :=
  b.donja ≤ a.donja && match b.gornja, a.gornja with
    | none, _ => true
    | some _, none => false
    | some nb, some na => na ≤ nb

/-- Nijednu vrednost ne dopuštaju obe odredbe. -/
def nespojive (a b : Granica) : Bool :=
  (match a.gornja with
    | none => false
    | some n => n < b.donja) ||
  (match b.gornja with
    | none => false
    | some n => n < a.donja)

theorem uklopljena_tacna {a b : Granica} (h : uklopljena a b = true) :
    ∀ x, a.dopusta x = true → b.dopusta x = true := by
  intro x hx
  rcases a with ⟨da, _ | na⟩ <;> rcases b with ⟨db, _ | nb⟩ <;>
    simp [uklopljena, dopusta] at h hx ⊢ <;> omega

/-- Provera `uklopljena` je tačna i potpuna za odredbu koja dopušta bar jednu vrednost. -/
theorem uklopljena_iff {a b : Granica} (ha : a.neprazna = true) :
    uklopljena a b = true ↔ ∀ x, a.dopusta x = true → b.dopusta x = true := by
  refine ⟨uklopljena_tacna, fun h => ?_⟩
  rcases a with ⟨da, _ | na⟩ <;> rcases b with ⟨db, _ | nb⟩ <;>
    simp [uklopljena, dopusta, neprazna] at ha h ⊢
  · exact h da (Nat.le_refl _)
  · have := h (max da (nb + 1)) (by omega)
    omega
  · exact h da (Nat.le_refl _) ha
  · exact ⟨(h da (Nat.le_refl _) ha).1, (h na ha (Nat.le_refl _)).2⟩

theorem nespojive_tacna {a b : Granica} (h : nespojive a b = true) :
    ∀ x, ¬ (a.dopusta x = true ∧ b.dopusta x = true) := by
  intro x
  rcases a with ⟨da, _ | na⟩ <;> rcases b with ⟨db, _ | nb⟩ <;>
    simp [nespojive, dopusta] at h ⊢ <;> omega

/-- Provera `nespojive` je tačna i potpuna za odredbe koje dopuštaju bar jednu vrednost. -/
theorem nespojive_iff {a b : Granica} (ha : a.neprazna = true) (hb : b.neprazna = true) :
    nespojive a b = true ↔ ∀ x, ¬ (a.dopusta x = true ∧ b.dopusta x = true) := by
  refine ⟨nespojive_tacna, fun h => ?_⟩
  have h := h (max a.donja b.donja)
  rcases a with ⟨da, _ | na⟩ <;> rcases b with ⟨db, _ | nb⟩ <;>
    simp [nespojive, dopusta, neprazna] at ha hb h ⊢ <;> omega

end Granica

/-- Ko sme da preduzme radnju: organi koje odredba za nju navodi. -/
structure Nadleznost where
  radnja : String
  organi : List String
  deriving DecidableEq, Repr

namespace Nadleznost

def ovlascen (n : Nadleznost) (organ : String) : Bool := n.organi.contains organ

/-- Nijedan organ nije ovlašćen po obe odredbe. -/
def nespojive (a b : Nadleznost) : Bool := a.organi.all fun o => !b.organi.contains o

theorem nespojive_tacna {a b : Nadleznost} (h : nespojive a b = true) :
    ∀ o, ¬ (a.ovlascen o = true ∧ b.ovlascen o = true) := by
  intro o ⟨ha, hb⟩
  simp [nespojive, ovlascen] at h ha hb
  exact h o ha hb

end Nadleznost

end SerbianLaw
