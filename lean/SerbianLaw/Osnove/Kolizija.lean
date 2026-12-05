import SerbianLaw.Osnove.Akt

/-!
# Razrešavanje kolizija: lex superior, lex specialis, lex posterior

Redosled provere na posmatrani dan `t` (`Datum`):
0. **Istovremena primena** – kolizija u primeni postoji samo ako se obe norme
   primenjuju na dan `t` (`Vazenje.primenjujeSeU`). Norma koja je na snazi a
   čija je primena odložena (`Vazenje.naSnaziU`) već je deo pravnog poretka i
   može biti predmet ocene ustavnosti, ali se još ne sudara u primeni. Vremensko važenje (`Vazenje`) beleži se za
   **pojedinačnu odredbu** (član/stav), a ne nužno poslednji glasnik celog akta.
1. **lex superior** – viši akt u parcijalnom poretku (`Polozaj.visiOd`, Ustav
   čl. 194–195) ima prednost; kolizija sa višim aktom je i pitanje ustavnosti
   ili zakonitosti (Ustavni sud).
2. **Neuporediva hijerarhija** – ako nijedan akt nije viši niti su istog nivoa
   i teritorije (npr. pravilnik ministarstva i statut AP, ili dve različite JLS),
   reč je o sukobu nadležnosti koji se ne rešava pravilima *lex specialis/posterior*.
3. **lex specialis** – među normama istog nivoa posebna norma ima prednost;
   gde su domeni formalizovani, specijalnost se može dokazati i semantički
   (`SemantickiPosebna`).
4. **lex posterior** – kasnija odredba istog nivoa i opštosti ima prednost
   (*lex posterior generalis non derogat legi priori speciali* sledi iz redosleda 3 → 4).
-/

namespace SerbianLaw

/-- Vremensko važenje pojedinačne norme (člana/stava), sa tri datuma iz
plana (objava, stupanje na snagu, početak primene) i datumom prestanka.
Vremenska osa je **kalendarski datum**: odložena primena se u propisima gotovo
uvek izražava datumom (npr. „primenjuju se od 1. januara 2028. godine“), a ne
brojem glasnika. Glasnik ostaje oznaka verzije u kojoj je odredba objavljena. -/
structure Vazenje where
  /-- Objava (broj glasila i datum) u kojoj je odredba uvedena ili izmenjena. -/
  objava : Objava
  /-- Dan stupanja na snagu. -/
  stupanjeNaSnagu : Datum
  /-- Dan početka primene, ako je odložen u odnosu na stupanje na snagu. -/
  pocetakPrimene : Option Datum := none
  /-- Prvi dan kada odredba više ne važi (izmena, ukidanje, odluka Ustavnog suda). -/
  prestanak : Option Datum := none
  deriving Repr

/-- Da li je norma **na snazi** (deo pravnog poretka) na dan `t`: od stupanja na
snagu do prestanka. Norma sa odloženom primenom je već na snazi (može biti
izmenjena ili predmet ocene ustavnosti), iako se još ne primenjuje. -/
def Vazenje.naSnaziU (v : Vazenje) (t : Datum) : Bool :=
  v.stupanjeNaSnagu.preIliJednako t && match v.prestanak with
    | none => true
    | some p => t.pre p

/-- Da li se norma **primenjuje** na dan `t`: na snazi je i počela je njena
primena (`pocetakPrimene`, ako je odložena). -/
def Vazenje.primenjujeSeU (v : Vazenje) (t : Datum) : Bool :=
  v.naSnaziU t && (v.pocetakPrimene.getD v.stupanjeNaSnagu).preIliJednako t

/-- Norma koja se primenjuje je i na snazi. -/
theorem Vazenje.primenjuje_se_implicira_na_snazi (v : Vazenje) (t : Datum)
    (h : v.primenjujeSeU t = true) : v.naSnaziU t = true := by
  simp [Vazenje.primenjujeSeU] at h
  exact h.1

/-- Odložena primena: pre dana početka primene norma se ne primenjuje,
bez obzira na to kada je stupila na snagu. -/
theorem Vazenje.ne_primenjuje_se_pre_primene (v : Vazenje) (p t : Datum)
    (hp : v.pocetakPrimene = some p) (ht : t.pre p = true) : v.primenjujeSeU t = false := by
  cases p with
  | mk pg pm pd =>
    cases t with
    | mk tg tm td =>
      simp [Vazenje.primenjujeSeU, hp, Datum.preIliJednako, Datum.pre] at ht ⊢
      omega

/-- Norma kao subjekt poređenja (vezana za položaj u hijerarhiji i važenje same odredbe). -/
structure Norma where
  ref : Referenca
  polozaj : Polozaj
  vazenje : Vazenje
  deriving Repr

inductive Pravilo where
  | lexSuperior
  | lexSpecialis
  | lexPosterior
  deriving DecidableEq, Repr

inductive Prednost where
  | prva
  | druga
  deriving DecidableEq, Repr

/-- Ishod analize sukoba dve norme u trenutku `t`. -/
inductive IshodKolizije where
  /-- Najmanje jedna norma se na dan `t` ne primenjuje (nije na snazi ili joj je
  primena odložena). -/
  | nijeIstovremenoUPrimeni
  /-- Sukob je razrešen pravnim pravilom. -/
  | razreseno (pravilo : Pravilo) (prednost : Prednost)
  /-- Akti nisu u odnosu nadređenosti niti na istom nivou/teritoriji (sukob nadležnosti). -/
  | neuporedivaHijerarhija
  /-- Nijedno automatsko pravilo ne razrešava sukob (potrebna pravna ocena). -/
  | potrebnaPravnaOcena
  deriving DecidableEq, Repr

/-- Semantička specijalnost na domenu činjeničnih stanja `α`:
norma `a` je strogo posebna u odnosu na `b` ako svaki slučaj na koji se primenjuje
`a` potpada i pod `b`, a postoji bar jedan slučaj pod `b` koji ne potpada pod `a`. -/
def SemantickiPosebna {α : Type} (domenA domenB : α → Prop) : Prop :=
  (∀ x, domenA x → domenB x) ∧ (∃ x, domenB x ∧ ¬ domenA x)

/-- Razrešava sukob u primeni dve norme na dan `t`.

*Lex posterior* poredi **objave** (datum, pa oznaku broja glasila), a ne dan
stupanja na snagu: kasnija je norma kojom je zakonodavac kasnije izrazio volju.
Stupanje na snagu i početak primene mogu biti proizvoljno odloženi (npr. raniji
zakon sa dužim *vacatio legis* stupa na snagu posle kasnijeg), pa ne određuju
koja je norma novija. Ako ni objava ne odlučuje, potrebna je pravna ocena. -/
def razresiU (t : Datum) (a b : Norma)
    (aPosebnaZaB bPosebnaZaA : Bool) : IshodKolizije :=
  if !(a.vazenje.primenjujeSeU t && b.vazenje.primenjujeSeU t) then
    .nijeIstovremenoUPrimeni
  else if a.polozaj.visiOd b.polozaj then
    .razreseno .lexSuperior .prva
  else if b.polozaj.visiOd a.polozaj then
    .razreseno .lexSuperior .druga
  else if !(a.polozaj.istiNivo b.polozaj) then
    .neuporedivaHijerarhija
  else if aPosebnaZaB && !bPosebnaZaA then
    .razreseno .lexSpecialis .prva
  else if bPosebnaZaA && !aPosebnaZaB then
    .razreseno .lexSpecialis .druga
  else match b.vazenje.objava.pre? a.vazenje.objava with
    | some true => .razreseno .lexPosterior .prva
    | _ => match a.vazenje.objava.pre? b.vazenje.objava with
      | some true => .razreseno .lexPosterior .druga
      | _ => .potrebnaPravnaOcena

/-- Ako barem jedna norma ne važi u trenutku `t`, nema istovremenog sukoba. -/
theorem nema_kolizije_van_vazenja (t : Datum) (a b : Norma) (s₁ s₂ : Bool)
    (h : a.vazenje.primenjujeSeU t = false ∨ b.vazenje.primenjujeSeU t = false) :
    razresiU t a b s₁ s₂ = .nijeIstovremenoUPrimeni := by
  cases h with
  | inl ha => simp [razresiU, ha]
  | inr hb => simp [razresiU, hb]

/-- Ustavna norma uvek ima prednost nad važećom normom nižeg akta. -/
theorem ustav_ima_prednost (t : Datum) (u n : Norma)
    (hvu : u.vazenje.primenjujeSeU t = true) (hvn : n.vazenje.primenjujeSeU t = true)
    (hu : u.polozaj = .ustav) (hn : n.polozaj ≠ .ustav)
    (s₁ s₂ : Bool) :
    razresiU t u n s₁ s₂ = .razreseno .lexSuperior .prva := by
  have hv : u.polozaj.visiOd n.polozaj = true :=
    hu ▸ Polozaj.ustav_visi_od_svih n.polozaj hn
  simp [razresiU, hvu, hvn, hv]

/-- Posebna ranija norma ima prednost nad opštom kasnijom normom istog nivoa. -/
theorem specialis_pre_posterior (t : Datum) (a b : Norma)
    (hva : a.vazenje.primenjujeSeU t = true) (hvb : b.vazenje.primenjujeSeU t = true)
    (hp : a.polozaj = b.polozaj) :
    razresiU t a b true false = .razreseno .lexSpecialis .prva := by
  have hir : a.polozaj.visiOd a.polozaj = false := Polozaj.visiOd_irefl a.polozaj
  simp [razresiU, hva, hvb, hp, Polozaj.visiOd_irefl, Polozaj.istiNivo]

/-- Neuporedivi akti (npr. pravilnik ministarstva i statut AP) daju ishod
`neuporedivaHijerarhija`, umesto proizvoljnog `lexSuperior` ili `lexPosterior`. -/
theorem neuporedivi_akti_nisu_lex_superior (t : Datum) (a b : Norma)
    (hva : a.vazenje.primenjujeSeU t = true) (hvb : b.vazenje.primenjujeSeU t = true)
    (hab : a.polozaj.visiOd b.polozaj = false)
    (hba : b.polozaj.visiOd a.polozaj = false)
    (hni : a.polozaj.istiNivo b.polozaj = false)
    (s₁ s₂ : Bool) :
    razresiU t a b s₁ s₂ = .neuporedivaHijerarhija := by
  simp [razresiU, hva, hvb, hab, hba, hni]

end SerbianLaw
