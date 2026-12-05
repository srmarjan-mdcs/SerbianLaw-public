import SerbianLaw.Osnove.Glasnik

/-!
# Pravni akti, parcijalna hijerarhija (DAG) i reference na odredbe

Hijerarhija prati Ustav RS, čl. 194 i 195, kao **parcijalni poredak** koji uzima
u obzir i vrstu akta i teritorijalnu nadležnost:
- Ustav > potvrđeni međunarodni ugovori > zakoni > republički podzakonski akti;
- zakoni > statuti i opšti akti AP i JLS (čl. 195 st. 2);
- uredba Vlade > pravilnik ministarstva/organa uprave;
- statut AP > opšti akt **iste** AP; statut JLS > opšti akt **iste** JLS (čl. 195 st. 3).

Akti bez ustavnog odnosa podređenosti (npr. pravilnik ministarstva i statut AP,
ili akti dve različite JLS) nisu hijerarhijski uporedivi.

**Otvorena pitanja (namerno neuporedivo dok se pravno ne razreši):** odnos
odluke Narodne skupštine prema zakonu (zavisi od vrste odluke), odnos opšteg
akta regulatornog tela prema uredbi Vlade, odnos uredbe prema odluci Vlade, i
odnos odluke Vlade prema pravilniku ministra donetom na osnovu izričitog
zakonskog ovlašćenja.

Svaka formalizovana odredba nosi `Referenca` na tačan član/stav/tačku, verziju
akta i (opciono) SHA-256 prefiks normalizovanog teksta stava.
-/

namespace SerbianLaw

/-- Teritorijalni nivo važenja akta (izvodi se iz položaja, vidi `Polozaj.teritorija`). -/
inductive Teritorija where
  | republika
  | ap (naziv : String)
  | jls (naziv : String)
  deriving DecidableEq, Repr, Inhabited

/-- Položaj akta u pravnom poretku: vrsta akta, a za pokrajinske i lokalne akte
i naziv AP/JLS. Teritorija je deo konstruktora, pa nekonzistentne kombinacije
(npr. statut AP sa republičkom teritorijom) nisu ni izrazive. -/
inductive Polozaj where
  | ustav
  | potvrdjeniMedjunarodniUgovor
  | zakon
  | odlukaNS
  | uredba
  | odlukaVlade
  | pravilnik
  | opstiAktRegulatora
  | statutAP (ap : String)
  | opstiAktAP (ap : String)
  | statutJLS (jls : String)
  | opstiAktJLS (jls : String)
  deriving DecidableEq, Repr, Inhabited

namespace Polozaj

/-- Teritorijalna nadležnost akta. -/
def teritorija : Polozaj → Teritorija
  | statutAP ap | opstiAktAP ap => .ap ap
  | statutJLS j | opstiAktJLS j => .jls j
  | _ => .republika

/-- Da li je položaj `a` strogo hijerarhijski viši od `b` po Ustavu RS čl. 194–195.
Ovo je **parcijalni poredak** (ne totalni): npr. pravilnik ministarstva i statut
AP, ili akti dve različite JLS, nisu uporedivi. -/
def visiOd : Polozaj → Polozaj → Bool
  | .ustav, .ustav => false
  | .ustav, _ => true
  | .potvrdjeniMedjunarodniUgovor, .ustav => false
  | .potvrdjeniMedjunarodniUgovor, .potvrdjeniMedjunarodniUgovor => false
  | .potvrdjeniMedjunarodniUgovor, _ => true
  | .zakon, .uredba
  | .zakon, .odlukaVlade
  | .zakon, .pravilnik
  | .zakon, .opstiAktRegulatora
  | .zakon, .statutAP _
  | .zakon, .opstiAktAP _
  | .zakon, .statutJLS _
  | .zakon, .opstiAktJLS _ => true
  | .uredba, .pravilnik => true
  | .statutAP a, .opstiAktAP b => a == b
  | .statutJLS a, .opstiAktJLS b => a == b
  | _, _ => false

/-- Dva akta su iste vrste i u istoj teritorijalnoj nadležnosti (pa se sukob
može razrešavati pravilima *lex specialis* i *lex posterior*). -/
def istiNivo (a b : Polozaj) : Bool := a == b

theorem ustav_visi_od_svih (b : Polozaj) (hb : b ≠ .ustav) :
    Polozaj.ustav.visiOd b = true := by
  cases b <;> simp_all [visiOd]

theorem visiOd_irefl (a : Polozaj) : a.visiOd a = false := by
  cases a <;> simp [visiOd]

theorem visiOd_asymm (a b : Polozaj) (h : a.visiOd b = true) : b.visiOd a = false := by
  cases a <;> cases b <;> simp_all [visiOd]

theorem visiOd_trans (a b c : Polozaj)
    (hab : a.visiOd b = true) (hbc : b.visiOd c = true) : a.visiOd c = true := by
  cases a <;> cases b <;> cases c <;> simp_all [visiOd]

/-- Pravilnik ministarstva i statut autonomne pokrajine nisu hijerarhijski
podređeni jedan drugom (oba moraju biti saglasna zakonu, čl. 195 st. 1–2). -/
theorem pravilnik_i_statutAP_neuporedivi (ap : String) :
    let p : Polozaj := .pravilnik
    let s : Polozaj := .statutAP ap
    p.visiOd s = false ∧ s.visiOd p = false := by
  simp [visiOd]

/-- Statut AP nije hijerarhijski nadređen statutu JLS van te pokrajine
(oba su neposredno podređena zakonu po čl. 195 st. 2). -/
theorem statutAP_i_statutJLS_neuporedivi (ap jls : String) :
    let sAP : Polozaj := .statutAP ap
    let sJLS : Polozaj := .statutJLS jls
    sAP.visiOd sJLS = false ∧ sJLS.visiOd sAP = false := by
  simp [visiOd]

/-- Statut jedne JLS nije viši od opšteg akta druge JLS. -/
theorem razlicite_jls_neuporedive (j1 j2 : String) (hne : j1 ≠ j2) :
    (Polozaj.statutJLS j1).visiOd (.opstiAktJLS j2) = false := by
  simp [visiOd, hne]

/-- Odluka Vlade i pravilnik ministra ostaju neuporedivi dok se pravno ne
potvrdi odnos (otvoreno pitanje, vidi zaglavlje). -/
theorem odlukaVlade_i_pravilnik_neuporedivi :
    Polozaj.odlukaVlade.visiOd .pravilnik = false ∧ Polozaj.pravilnik.visiOd .odlukaVlade = false := by
  simp [visiOd]

end Polozaj

/-- Pravni akt sa istorijom objavljivanja (osnovni tekst + izmene). -/
structure Akt where
  id : String
  naziv : String
  /-- Vrsta akta (sa teritorijom za pokrajinske i lokalne akte). -/
  polozaj : Polozaj
  /-- Osnovni tekst i izmene, redom objavljivanja. -/
  objave : List Objava
  deriving Repr

/-- Brojevi glasila u kojima je akt objavljen (osnovni tekst + izmene). -/
def Akt.glasnici (a : Akt) : List Glasnik := a.objave.map (·.glasnik)

/-- Poslednji Službeni glasnik = oznaka važeće verzije prečišćenog teksta. -/
def Akt.verzija (a : Akt) : Option Glasnik := a.glasnici.getLast?

/-- Referenca na odredbu: akt, član, stav (0 = ceo član), tačka (0 = ceo stav),
verzija teksta (`"47/2026"`), opcioni glasnik za samostalni član zakona o
izmenama i opcioni SHA-256 prefiks normalizovanog teksta (12 hex znakova). -/
structure Referenca where
  akt : String
  clan : String
  stav : Nat := 0
  tacka : Nat := 0
  verzija : String
  samostalniGlasnik : Option String := none
  tekstHash : Option String := none
  deriving DecidableEq, Repr, Inhabited

/-- Konstruktor za referencu na član/stav (uz opcioni `tekstHash`). -/
def ref (akt clan : String) (stav : Nat) (verzija : String)
    (tekstHash : Option String := none) : Referenca :=
  { akt, clan, stav, verzija, tekstHash }

/-- Konstruktor za referencu na konkretnu tačku u stavu. -/
def refT (akt clan : String) (stav tacka : Nat) (verzija : String)
    (tekstHash : Option String := none) : Referenca :=
  { akt, clan, stav, tacka, verzija, tekstHash }

/-- Konstruktor za referencu na samostalni član zakona o izmenama. -/
def refIzm (akt glasnikIzmene clan : String) (stav : Nat) (verzija : String)
    (tekstHash : Option String := none) : Referenca :=
  { akt, clan, stav, verzija, samostalniGlasnik := some glasnikIzmene, tekstHash }

def Referenca.citat (r : Referenca) : String :=
  let izm := match r.samostalniGlasnik with
    | none => ""
    | some g => s!" (samostalni čl. iz {g})"
  let st := if r.stav = 0 then "" else s!" st. {r.stav}"
  let t := if r.tacka = 0 then "" else s!" tač. {r.tacka}"
  s!"{r.akt} čl. {r.clan}{st}{t}{izm} (verzija zaključno sa Sl. glasnikom {r.verzija})"

end SerbianLaw
