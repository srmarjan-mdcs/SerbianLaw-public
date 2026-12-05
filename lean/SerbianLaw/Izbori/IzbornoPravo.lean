import SerbianLaw.Osnove.Akt
import SerbianLaw.Osnove.Kolizija

/-!
# Izborno pravo: Ustav čl. 52 i izborni zakoni

Formalizuju se uslovi za aktivno i pasivno biračko pravo i proverava njihov
odnos prema ustavnoj garanciji.

Pretpostavka modela (Porodični zakon): lice nad kojim je produženo roditeljsko
pravo nema punu poslovnu sposobnost; „poslovno sposoban“ u smislu Ustava znači
da lice nije lišeno poslovne sposobnosti i da nad njim nije produženo
roditeljsko pravo.
-/

namespace SerbianLaw.Izbori

inductive PoslovnaSposobnost where
  | puna
  /-- Delimično lišenje; `nesposobanZaIzbornoPravo` = sud je u rešenju utvrdio
  da je lice nesposobno da vrši izborno pravo. -/
  | delimicnoLisen (nesposobanZaIzbornoPravo : Bool)
  | potpunoLisen
  deriving DecidableEq, Repr

structure Lice where
  drzavljaninRS : Bool
  punoletan : Bool
  produzenoRoditeljskoPravo : Bool
  sposobnost : PoslovnaSposobnost
  /-- Prebivalište na teritoriji posmatrane jedinice lokalne samouprave. -/
  prebivalisteUJLS : Bool
  deriving DecidableEq, Repr

def poslovnoSposoban (l : Lice) : Bool :=
  l.sposobnost == .puna && !l.produzenoRoditeljskoPravo

/-- Uslov iz st. 1 i st. 2 izbornih zakona (zajednički za ZINP, ZIPR i ZLI):
nije potpuno lišen; delimično lišen samo ako sud nije utvrdio nesposobnost
za vršenje izbornog prava. -/
def sposobnostPoIzbornimZakonima : PoslovnaSposobnost → Bool
  | .puna => true
  | .delimicnoLisen nesposoban => !nesposoban
  | .potpunoLisen => false

/-- Ustav čl. 52 st. 1: „Svaki punoletan, poslovno sposoban državljanin
Republike Srbije ima pravo da bira i da bude biran.“ -/
def ustav52 (l : Lice) : Bool :=
  l.punoletan && poslovnoSposoban l && l.drzavljaninRS

def ref_ustav52 : Referenca := ref "ustav-rs" "52" 1 "16/2022" (some "418c5ded6460")

/-- ZINP čl. 3 st. 1–2. -/
def zinp3 (l : Lice) : Bool :=
  l.drzavljaninRS && l.punoletan && !l.produzenoRoditeljskoPravo &&
    sposobnostPoIzbornimZakonima l.sposobnost

def ref_zinp3_1 : Referenca := ref "zinp" "3" 1 "47/2026" (some "6eb7be364b39")
def ref_zinp3_2 : Referenca := ref "zinp" "3" 2 "47/2026" (some "18ef57f0c1ea")

/-- ZIPR čl. 3 st. 1–2 (isti uslovi kao ZINP). -/
def zipr3 (l : Lice) : Bool :=
  l.drzavljaninRS && l.punoletan && !l.produzenoRoditeljskoPravo &&
    sposobnostPoIzbornimZakonima l.sposobnost

def ref_zipr3_1 : Referenca := ref "zipr" "3" 1 "47/2026" (some "8a64caf3b5e8")

/-- ZLI čl. 3 st. 1–2: dodatno prebivalište na teritoriji JLS. -/
def zli3 (l : Lice) : Bool :=
  zinp3 l && l.prebivalisteUJLS

def ref_zli3_1 : Referenca := ref "zli" "3" 1 "47/2026" (some "d69f376986ba")

/-! ## Provere saglasnosti -/

/-- **Saglasnost:** svako lice kome Ustav (čl. 52) garantuje izborno pravo
ima to pravo i po ZINP (čl. 3). -/
theorem zinp3_postuje_ustav52 (l : Lice) : ustav52 l = true → zinp3 l = true := by
  obtain ⟨d, p, r, s, j⟩ := l
  cases s <;> cases d <;> cases p <;> cases r <;>
    simp [ustav52, zinp3, poslovnoSposoban, sposobnostPoIzbornimZakonima]

/-- ZINP je **širi** od ustavnog minimuma: lice delimično lišeno poslovne
sposobnosti (bez sudskog utvrđenja nesposobnosti za izborno pravo) može da
glasa. Ovo nije kolizija – zakon proširuje garanciju, a ne sužava je. -/
theorem zinp3_siri_od_ustav52 : ∃ l, zinp3 l = true ∧ ustav52 l = false :=
  ⟨⟨true, true, false, .delimicnoLisen false, true⟩, by decide, by decide⟩

/-- ZIPR i ZINP definišu isti krug birača. -/
theorem zipr3_eq_zinp3 (l : Lice) : zipr3 l = zinp3 l := rfl

/-- **Razlika (kandidat):** ZLI sužava krug u odnosu na čl. 52 Ustava jer
traži prebivalište u JLS. Lean dokazuje da razlika postoji; da li je ona
dopuštena (ograničenje svojstveno lokalnoj samoupravi) je pravna ocena –
videti `Kolizije/Pilot.lean`. -/
theorem zli3_uzi_od_ustav52 : ∃ l, ustav52 l = true ∧ zli3 l = false :=
  ⟨⟨true, true, false, .puna, false⟩, by decide, by decide⟩

theorem zli3_postuje_ustav52_uz_prebivaliste (l : Lice) (h : l.prebivalisteUJLS = true) :
    ustav52 l = true → zli3 l = true := by
  intro hu
  simp [zli3, zinp3_postuje_ustav52 l hu, h]

/-- Semantički *lex specialis*: krug birača po ZLI je strogi podskup kruga
birača po ZINP (svaki birač na lokalnim izborima ima biračko pravo i na
parlamentarnim, ali ne i obrnuto bez prebivališta u posmatranoj JLS). -/
theorem zli3_semanticki_poseban_u_odnosu_na_zinp3 :
    SemantickiPosebna (fun l => zli3 l = true) (fun l => zinp3 l = true) := by
  constructor
  · intro l h
    simp [zli3] at h
    exact h.1
  · exact ⟨⟨true, true, false, .puna, false⟩, by decide, by decide⟩

end SerbianLaw.Izbori
