import Lean
import SerbianLaw.Osnove.Kolizija
import SerbianLaw.Osnove.Akti
import SerbianLaw.Izbori.IzbornoPravo
import SerbianLaw.Izbori.Rokovi
import SerbianLaw.Izbori.Raspodela

/-!
# Registar nalaza – pilot provera kompatibilnosti

Kolizije se otkrivaju u dva koraka:
1. **kandidati** – pretraga korpusa (`alati/kandidati_kolizija.py`, kasnije i
   LLM) predlaže parove odredbi koje uređuju isto pitanje različito;
2. **potvrda** – gde je odredba formalizovana, Lean dokazuje saglasnost ili
   daje kontraprimer. Pravnu kvalifikaciju (da li je razlika dopuštena)
   daje čovek; status to beleži.

Svaki nalaz upućuje na tačne odredbe (član, stav, verzija) i na teoremu.
-/

namespace SerbianLaw.Kolizije

open SerbianLaw.Izbori

inductive Status where
  /-- Lean je dokazao da je niža norma saglasna višoj. -/
  | saglasno
  /-- Lean je dokazao razliku; pravna ocena: razlika je dopuštena. -/
  | razlikaDopustena
  /-- Lean je dokazao razliku; potrebna pravna ocena / zavisi od tumačenja. -/
  | kandidatZaOcenu
  /-- Potvrđena kolizija između dve norme. -/
  | kolizija
  /-- Formalno dokazana unutrašnja anomalija/paradoks (npr. nemonotonost) unutar propisa. -/
  | anomalija
  /-- Formalno dokazana pravna praznina u zakonu (zahteva proveru podzakonskih akata). -/
  | pravnaPraznina
  deriving DecidableEq, Repr

/-- Odredbe na koje se nalaz odnosi, razdvojene po vrsti odnosa da se
unutrašnje anomalije i praznine ne mešaju sa vertikalnim kolizijama (`visa`/`niza`). -/
inductive PredmetNalaza where
  /-- Vertikalna provera saglasnosti više i niže norme. -/
  | vertikalni (visa niza : Referenca)
  /-- Horizontalno poređenje dve norme istog nivoa. -/
  | horizontalni (prva druga : Referenca)
  /-- Svojstvo, anomalija ili pravna praznina unutar jednog propisa. -/
  | unutrasnji (odredbe : List Referenca)
  deriving Repr

structure Nalaz where
  id : String
  predmet : PredmetNalaza
  opis : String
  status : Status
  /-- Ime teoreme koja potvrđuje nalaz. -/
  dokaz : Lean.Name
  deriving Repr

def nalazi : List Nalaz :=
  [ { id := "K-0001", predmet := .vertikalni ref_ustav52 ref_zinp3_1,
      opis := "Krug birača po ZINP obuhvata sve kojima Ustav garantuje izborno pravo.",
      status := .saglasno, dokaz := ``zinp3_postuje_ustav52 },
    { id := "K-0002", predmet := .vertikalni ref_ustav52 ref_zinp3_2,
      opis := "ZINP proširuje pravo na lica delimično lišena poslovne sposobnosti (šire od Ustava, ne uže).",
      status := .razlikaDopustena, dokaz := ``zinp3_siri_od_ustav52 },
    { id := "K-0003", predmet := .vertikalni ref_ustav52 ref_zli3_1,
      opis := "ZLI traži prebivalište u JLS, čega u čl. 52 st. 1 Ustava nema. Prebivalište ne oduzima izborno pravo, nego određuje u kojoj jedinici lokalne samouprave se ostvaruje: po čl. 176 st. 1 Ustava lokalnu samoupravu ostvaruju građani, neposredno ili preko svojih izabranih predstavnika, a po čl. 52 st. 3 izborno pravo se štiti u skladu sa zakonom. Razlika je dopuštena.",
      status := .razlikaDopustena, dokaz := ``zli3_uzi_od_ustav52 },
    { id := "K-0004", predmet := .vertikalni Rokovi.ref_ustav101 Rokovi.ref_zinp60,
      opis := "Svaki dan glasanja dopušten po ZINP (45–60) je u ustavnom roku od 60 dana.",
      status := .saglasno, dokaz := ``Rokovi.zinp60_saglasan_ustav101 },
    { id := "K-0005", predmet := .vertikalni Rokovi.ref_ustav114 Rokovi.ref_zipr22,
      opis := "Ako se „okončanje“ izbora tumači kao poslednje (ponovno) glasanje, ZIPR dopušta tok koji prekoračuje 60 dana (npr. prvo glasanje 60. dana, ponovno 74. dana po rokovima iz čl. 22 st. 1). Pod blažim tumačenjem saglasno.",
      status := .kandidatZaOcenu, dokaz := ``Rokovi.zipr_sa_resenjem_prekoracuje_ustav114 },
    { id := "K-0006", predmet := .unutrasnji [Raspodela.ref_cenzus, Raspodela.ref_manjine],
      opis := "Anomalija (nemonotonost manjinskog praga) unutar ZINP: uvećanje količnika +35% važi samo ispod 3%, pa manjinska lista prelaskom cenzusa (2.999 → 3.000 glasova na 100.000 birača) gubi 3 mandata zbog jednog glasa više.",
      status := .anomalija, dokaz := ``Raspodela.nemonotonost_manjinskog_praga },
    { id := "K-0007", predmet := .unutrasnji [Raspodela.ref_dhondt, Raspodela.ref_jednaki_kolicnici],
      opis := "Pravna praznina unutar ZINP: čl. 129 st. 3 prednost pri istom količniku daje listi sa više glasova, ali ne uređuje slučaj kada su jednaki i količnik i broj glasova – kod 3 liste sa po 30.000 glasova to ostavlja poslednji (250.) mandat neodređenim. Potrebno proveriti da li RIK-ovo uputstvo za sprovođenje izbora uređuje ovaj slučaj (npr. žrebom).",
      status := .pravnaPraznina, dokaz := ``Raspodela.neresen_poslednji_mandat_menja_ishod } ]

-- Sve teoreme na koje registar upućuje zaista postoje (proverava se pri build-u).
#eval show Lean.Elab.Command.CommandElabM Unit from do
  let env ← Lean.getEnv
  for n in nalazi do
    unless env.contains n.dokaz do
      throwError s!"Nalaz {n.id}: ne postoji teorema {n.dokaz}"

/-- Primer primene parcijalne hijerarhije i vremenskog važenja na nalaz K-0003:
na dan 5. 12. 2026. obe norme su na snazi, a prednost ima Ustav (lex superior).
Ustav je stupio na snagu danom proglašenja (8. 11. 2006), pre objave u Sl. glasniku. -/
example :
    razresiU ⟨2026, 12, 5⟩
      { ref := ref_ustav52, polozaj := .ustav,
        vazenje := { objava := ⟨Glasnik.rs 98 2006, some ⟨2006, 11, 10⟩⟩,
                     stupanjeNaSnagu := ⟨2006, 11, 8⟩ } }
      { ref := ref_zli3_1, polozaj := .zakon,
        vazenje := { objava := ⟨Glasnik.rs 14 2022, some ⟨2022, 2, 4⟩⟩,
                     stupanjeNaSnagu := ⟨2022, 2, 12⟩ } }
      false false
    = .razreseno .lexSuperior .prva := by decide

/-- Primer neuporedive hijerarhije: pravilnik ministarstva i statut AP Vojvodine
nisu u odnosu podređenosti, pa `razresiU` vraća `neuporedivaHijerarhija`. -/
example :
    razresiU ⟨2026, 12, 5⟩
      { ref := ref "primer-pravilnik" "1" 1 "1/2025",
        polozaj := .pravilnik,
        vazenje := { objava := ⟨Glasnik.rs 1 2025, none⟩, stupanjeNaSnagu := ⟨2025, 1, 10⟩ } }
      { ref := ref "statut-apv" "1" 1 "20/2014",
        polozaj := .statutAP "AP Vojvodina",
        vazenje := { objava := ⟨Glasnik.rs 20 2014, none⟩, stupanjeNaSnagu := ⟨2014, 3, 1⟩ } }
      false false
    = .neuporedivaHijerarhija := by decide

/-- ZINP, samostalni čl. 17 Zakona o izmenama i dopunama (Sl. glasnik RS 47/2026):
odložena primena pojedinih odredbi od 1. 1. 2028. -/
def ref_zinp_izm47_17 : Referenca := refIzm "zinp" "47/2026" "17" 1 "47/2026" (some "35faffc9f89d")

/-- Odredba uvedena izmenama ZINP 47/2026 čija je primena odložena do 1. 1. 2028.
Datumi objave i stupanja na snagu 47/2026 još nisu uneti u korpus, pa su parametri. -/
def odlozenaOdredbaZinp47 (objava : Objava) (stupanje : Datum) : Norma :=
  { ref := ref_zinp_izm47_17, polozaj := .zakon,
    vazenje := { objava, stupanjeNaSnagu := stupanje, pocetakPrimene := some ⟨2028, 1, 1⟩ } }

/-- Odložena primena iz korpusa: po čl. 17 Zakona o izmenama i dopunama ZINP
(Sl. glasnik RS 47/2026) odredbe čl. 3, 4 i 6–10 tog zakona primenjuju se od
1. 1. 2028. Ako su izmene stupile na snagu do 1. 6. 2027, takva odredba je tog
dana **na snazi** (deo pravnog poretka, podložna oceni ustavnosti), ali se **ne
primenjuje**, pa nije u koliziji u primeni ni sa jednom drugom normom. -/
theorem odlozena_primena_zinp_47_2026 (objava : Objava) (stupanje : Datum) (druga : Norma)
    (s₁ s₂ : Bool) (hst : stupanje.preIliJednako ⟨2027, 6, 1⟩ = true) :
    (odlozenaOdredbaZinp47 objava stupanje).vazenje.naSnaziU ⟨2027, 6, 1⟩ = true ∧
    razresiU ⟨2027, 6, 1⟩ (odlozenaOdredbaZinp47 objava stupanje) druga s₁ s₂
      = .nijeIstovremenoUPrimeni := by
  constructor
  · simp [odlozenaOdredbaZinp47, Vazenje.naSnaziU, hst]
  · apply nema_kolizije_van_vazenja
    left
    exact Vazenje.ne_primenjuje_se_pre_primene _ ⟨2028, 1, 1⟩ _ rfl (by decide)

end SerbianLaw.Kolizije
