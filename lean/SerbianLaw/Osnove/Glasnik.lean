/-!
# Službeni glasnik Republike Srbije i datumi važenja

Broj Službenog glasnika (`broj/godina`, uz vrstu glasila) je osnovna oznaka
verzije propisa. Razlikovanje vrste glasila sprečava pogrešno poređenje brojeva
iz različitih serija (npr. „Sl. glasnik RS“ vs „Sl. glasnik RS – Međunarodni
ugovori“). Pored broja glasnika, `Datum` omogućava precizan vremenski model sa
tri datuma (objava, stupanje na snagu, početak primene).
-/

namespace SerbianLaw

/-- Kalendarski datum (YYYY-MM-DD). -/
structure Datum where
  godina : Nat
  mesec : Nat
  dan : Nat
  deriving DecidableEq, Repr, Inhabited

namespace Datum

def pre (a b : Datum) : Bool :=
  a.godina < b.godina ||
    (a.godina == b.godina &&
      (a.mesec < b.mesec || (a.mesec == b.mesec && a.dan < b.dan)))

def preIliJednako (a b : Datum) : Bool :=
  a == b || a.pre b

private def pad2 (n : Nat) : String :=
  if n < 10 then s!"0{n}" else s!"{n}"

def toString (d : Datum) : String :=
  s!"{d.godina}-{pad2 d.mesec}-{pad2 d.dan}"

instance : ToString Datum := ⟨Datum.toString⟩

theorem pre_irefl (a : Datum) : a.pre a = false := by
  simp [pre]

/-- Prestupna godina po gregorijanskom kalendaru. -/
def prestupna (g : Nat) : Bool :=
  (g % 4 == 0 && g % 100 != 0) || g % 400 == 0

/-- Broj dana u mesecu (0 za nepostojeći mesec). -/
def danaUMesecu (g m : Nat) : Nat :=
  match m with
  | 1 | 3 | 5 | 7 | 8 | 10 | 12 => 31
  | 4 | 6 | 9 | 11 => 30
  | 2 => if prestupna g then 29 else 28
  | _ => 0

/-- Datum postoji u kalendaru (mesec 1–12, dan od 1 do broja dana u mesecu). -/
def ispravan (d : Datum) : Bool :=
  1 ≤ d.dan && d.dan ≤ danaUMesecu d.godina d.mesec

#guard (Datum.mk 2028 2 29).ispravan
#guard !(Datum.mk 2026 2 29).ispravan
#guard !(Datum.mk 2026 2 31).ispravan
#guard !(Datum.mk 2026 4 31).ispravan
#guard !(Datum.mk 1900 2 29).ispravan
#guard (Datum.mk 2000 2 29).ispravan
#guard !(Datum.mk 2026 13 1).ispravan

end Datum

/-- Vrsta službenog glasila (brojevi u različitim glasilima teku nezavisno). -/
inductive VrstaGlasila where
  /-- „Službeni glasnik RS“ -/
  | rs
  /-- „Službeni glasnik RS – Međunarodni ugovori“ -/
  | medjunarodniUgovori
  /-- „Službeni list AP Vojvodine“ -/
  | apv
  /-- Službeni list jedinice lokalne samouprave -/
  | jls (naziv : String)
  deriving DecidableEq, Repr, Inhabited

/-- Oznaka broja službenog glasila, npr. `98/2006` u Sl. glasniku RS.
Ovo je **identitet** broja (broj, godina, glasilo); datum objave se vodi
odvojeno u `Objava`, da dva zapisa istog broja (sa i bez unetog datuma) ne bi
bila različita po jednakosti. -/
structure Glasnik where
  broj : Nat
  godina : Nat
  glasilo : VrstaGlasila := .rs
  deriving DecidableEq, Repr, Inhabited

/-- Objavljivanje akta (ili izmene) u određenom broju glasila, uz datum objave
kada je poznat (`meta.json → sluzbeni_glasnik[].datum_objave`). -/
structure Objava where
  glasnik : Glasnik
  datum : Option Datum := none
  deriving DecidableEq, Repr, Inhabited

namespace Glasnik

/-- Skraćeni konstruktor za „Službeni glasnik RS“. -/
def rs (broj godina : Nat) : Glasnik :=
  { broj, godina, glasilo := .rs }

/-- Skraćeni konstruktor za „Službeni glasnik RS – Međunarodni ugovori“. -/
def mu (broj godina : Nat) : Glasnik :=
  { broj, godina, glasilo := .medjunarodniUgovori }

/-- Redosled objavljivanja po samoj oznaci broja. U istom glasilu odlučuju
godina pa broj; brojevi iz različitih glasila uporedivi su samo po godini, pa
je rezultat `none` za istu godinu (tada odlučuje datum objave, vidi `Objava.pre?`). -/
def pre? (a b : Glasnik) : Option Bool :=
  if a.godina != b.godina then
    some (a.godina < b.godina)
  else if a.glasilo == b.glasilo then
    some (a.broj < b.broj)
  else
    none

/-- `a` je dokazano objavljen pre `b` (`false` ako nije ili ako su neuporedivi). -/
def pre (a b : Glasnik) : Bool :=
  (a.pre? b).getD false

def toString (g : Glasnik) : String :=
  match g.glasilo with
  | .rs => s!"{g.broj}/{g.godina}"
  | .medjunarodniUgovori => s!"MU {g.broj}/{g.godina}"
  | .apv => s!"APV {g.broj}/{g.godina}"
  | .jls naziv => s!"{naziv} {g.broj}/{g.godina}"

instance : ToString Glasnik := ⟨Glasnik.toString⟩

/-- Parsira oznaku oblika `"47/2026"` (Sl. glasnik RS) ili `"MU 5/2020"`. -/
def parse? (s : String) : Option Glasnik :=
  let trimmed := s.trim
  let (glasilo, ostatak) :=
    if trimmed.startsWith "MU " then (.medjunarodniUgovori, (trimmed.drop 3).trim)
    else if trimmed.startsWith "APV " then (.apv, (trimmed.drop 4).trim)
    else (.rs, trimmed)
  match ostatak.splitOn "/" with
  | [b, g] => do pure { broj := ← b.toNat?, godina := ← g.toNat?, glasilo }
  | _ => none

theorem pre_irefl (a : Glasnik) : a.pre a = false := by
  simp [pre, pre?]

/-- Dva broja iz iste godine u različitim glasilima nisu uporediva po samoj
oznaci (potreban je datum objave). -/
theorem razlicita_glasila_iste_godine_neuporediva (b₁ b₂ g : Nat) :
    (Glasnik.rs b₁ g).pre? (Glasnik.mu b₂ g) = none := by
  simp [rs, mu, pre?]

#guard Glasnik.parse? "115/2021" == some (Glasnik.rs 115 2021)
#guard Glasnik.parse? "MU 5/2020" == some (Glasnik.mu 5 2020)
example : (Glasnik.rs 98 2006).pre (Glasnik.rs 115 2021) = true := by decide

end Glasnik

namespace Objava

/-- Redosled dve objave: prvo po datumu (kad su oba poznata i različita),
zatim po oznaci broja glasila. -/
def pre? (a b : Objava) : Option Bool :=
  match a.datum, b.datum with
  | some da, some db => if da == db then a.glasnik.pre? b.glasnik else some (da.pre db)
  | _, _ => a.glasnik.pre? b.glasnik

-- Isti broj glasila je isti identitet bez obzira na to da li je datum unet.
#guard Glasnik.parse? "14/2022" == some (Objava.mk (Glasnik.rs 14 2022) (some ⟨2022, 2, 4⟩)).glasnik

end Objava
end SerbianLaw
