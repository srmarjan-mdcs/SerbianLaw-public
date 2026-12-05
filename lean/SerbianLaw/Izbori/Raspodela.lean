import SerbianLaw.Osnove.Akt

/-!
# Raspodela mandata – ZINP čl. 128, 129 i 140

* čl. 128: cenzus 3% od broja birača koji su glasali; ako ga nijedna lista ne
  pređe, učestvuju sve liste koje su dobile glasove;
* čl. 129: sistem najvećeg količnika (D'Hondt) – glasovi / 1, 2, …, 250;
  pri jednakim količnicima prednost ima lista sa više glasova; lista ne može
  dobiti više mandata nego što ima kandidata;
* čl. 140: lista nacionalne manjine učestvuje i ispod 3%, a njeni količnici
  se (ako je ispod 3%) uvećavaju za 35%.

Pored izvršive specifikacije, u ovom modulu se dokazuju opšte invarijante
raspodele i dva značajna formalna nalaza:
1. **Nemonotonost manjinskog praga** (`nemonotonost_manjinskog_praga`): zbog
   uvećanja količnika od +35% samo ispod 3% (čl. 140 st. 2), manjinska lista
   može *izgubiti* mandate kada dobije *više* glasova i pređe 3%.
2. **Neuređeno izjednačenje** (`neresen_poslednji_mandat_menja_ishod`): ZINP čl. 129
   st. 3 ne propisuje pravilo za slučaj kada liste imaju i isti količnik i isti
   broj glasova, a izjednačenje odlučuje o poslednjem mandatu.
-/

namespace SerbianLaw.Izbori.Raspodela

def ref_cenzus : Referenca := ref "zinp" "128" 1 "47/2026" (some "496eef18a826")
def ref_dhondt : Referenca := ref "zinp" "129" 2 "47/2026" (some "08d140596f40")
def ref_jednaki_kolicnici : Referenca := ref "zinp" "129" 3 "47/2026" (some "32b59929d99e")
def ref_manjine : Referenca := ref "zinp" "140" 2 "47/2026" (some "63db7c489691")

structure Lista where
  naziv : String
  glasovi : Nat
  manjinska : Bool := false
  brojKandidata : Nat := 250
  deriving Repr, Inhabited, DecidableEq

/-- čl. 128 st. 1: najmanje 3% od broja birača koji su glasali. -/
def presaoCenzus (glasali : Nat) (l : Lista) : Bool := 100 * l.glasovi ≥ 3 * glasali

/-- Faktor količnika u procentima (čl. 140 st. 2: +35% za manjinske liste ispod cenzusa). -/
def faktor (glasali : Nat) (l : Lista) : Nat :=
  if l.manjinska && !presaoCenzus glasali l then 135 else 100

/-- Liste koje učestvuju u raspodeli (čl. 128 i čl. 140 st. 1).
Lista bez ijednog glasa (`glasovi = 0`) ne učestvuje, čak i ako je manjinska. -/
def ucestvuje (glasali : Nat) (liste : List Lista) (l : Lista) : Bool :=
  l.glasovi > 0 &&
    (if liste.any (presaoCenzus glasali) then presaoCenzus glasali l || l.manjinska
     else true)

/-- Da li je sledeći količnik liste `a` (sa `ma` mandata) strogo bolji od sledećeg
količnika liste `b`; jednaki količnici → više glasova (čl. 129 st. 3). -/
def bolji (glasali : Nat) (a : Lista) (ma : Nat) (b : Lista) (mb : Nat) : Bool :=
  let qa := a.glasovi * faktor glasali a * (mb + 1)
  let qb := b.glasovi * faktor glasali b * (ma + 1)
  qa > qb || (qa == qb && a.glasovi > b.glasovi)

/-- Da li su dve liste potpuno izjednačene i po količniku i po broju glasova
(slučaj koji ZINP čl. 129 st. 3 ne uređuje). -/
def potpunoIzjednacene (glasali : Nat) (a : Lista) (ma : Nat) (b : Lista) (mb : Nat) : Bool :=
  let qa := a.glasovi * faktor glasali a * (mb + 1)
  let qb := b.glasovi * faktor glasali b * (ma + 1)
  qa == qb && a.glasovi == b.glasovi

/-- Da li je kandidat na indeksu `i` podoban za dodelu sledećeg mandata. -/
def podoban (glasali : Nat) (liste : List Lista) (mandati : List Nat) (i : Nat) : Bool :=
  match liste[i]?, mandati[i]? with
  | some l, some m => ucestvuje glasali liste l && m < l.brojKandidata
  | _, _ => false

/-- Dodeljuje jedan mandat: indeks liste sa najvećim sledećim količnikom.
Napomena: kod potpunog izjednačenja (`potpunoIzjednacene = true`) zadržava
raniju listu u nizu; za proveru nejednoznačnosti videti `imaNeresenogKandidata`. -/
def sledeci (glasali : Nat) (liste : List Lista) (mandati : List Nat) : Option Nat :=
  let kandidati := (List.range liste.length).filter (podoban glasali liste mandati)
  kandidati.foldl (fun best i =>
    match best with
    | none => some i
    | some j => if bolji glasali liste[i]! mandati[i]! liste[j]! mandati[j]! then some i else some j)
    none

/-- Proverava da li za sledeći mandat postoje dve različite liste koje su potpuno
izjednačene (isti količnik i isti broj glasova) sa pobedničkim kandidatom. -/
def imaNeresenogKandidata (glasali : Nat) (liste : List Lista) (mandati : List Nat) : Bool :=
  match sledeci glasali liste mandati with
  | none => false
  | some j =>
    let kandidati := (List.range liste.length).filter (podoban glasali liste mandati)
    kandidati.any fun i =>
      i != j && potpunoIzjednacene glasali liste[i]! mandati[i]! liste[j]! mandati[j]!

/-- Jedan korak raspodele. -/
def dodeliJedan (glasali : Nat) (liste : List Lista) (mandati : List Nat) : List Nat :=
  match sledeci glasali liste mandati with
  | none => mandati
  | some i => mandati.set i (mandati[i]! + 1)

/-- Iterativna raspodela `k` preostalih mandata. -/
def raspodelaKoraci (k glasali : Nat) (liste : List Lista) (mandati : List Nat) : List Nat :=
  match k with
  | 0 => mandati
  | n + 1 => raspodelaKoraci n glasali liste (dodeliJedan glasali liste mandati)

/-- Raspodela `ukupno` mandata (250 za Narodnu skupštinu). -/
def raspodela (ukupno glasali : Nat) (liste : List Lista) : List Nat :=
  raspodelaKoraci ukupno glasali liste (List.replicate liste.length 0)

/-! ## Opšte invarijante raspodele -/

/-- Lista bez glasova nikada ne učestvuje u raspodeli (čak ni ako je manjinska). -/
theorem nula_glasova_ne_ucestvuje (glasali : Nat) (liste : List Lista) (l : Lista)
    (h0 : l.glasovi = 0) : ucestvuje glasali liste l = false := by
  simp [ucestvuje, h0]

private theorem foldl_best_mem (P : Nat → Prop) (f : Nat → Nat → Bool) :
    ∀ (xs : List Nat) (acc : Option Nat),
      (∀ j, acc = some j → P j) →
      (∀ x ∈ xs, P x) →
      ∀ r, xs.foldl (fun best i =>
        match best with
        | none => some i
        | some j => if f i j then some i else some j) acc = some r →
      P r
  | [], acc, hacc, _, r, hr => hacc r hr
  | x :: xs, acc, hacc, hxs, r, hr => by
    apply foldl_best_mem P f xs _ _ (fun y hy => hxs y (List.mem_cons_of_mem x hy)) r hr
    intro j hj
    cases acc with
    | none =>
      simp only [Option.some.injEq] at hj
      subst hj
      exact hxs x (List.mem_cons_self ..)
    | some b =>
      by_cases hfx : f x b = true
      · simp only [hfx, ↓reduceIte, Option.some.injEq] at hj
        subst hj
        exact hxs x (List.mem_cons_self ..)
      · simp only [hfx, Bool.false_eq_true, ↓reduceIte, Option.some.injEq] at hj
        subst hj
        exact hacc b rfl

/-- Svaki indeks koji vrati `sledeci` je u granicama i zadovoljava `podoban`. -/
theorem sledeci_spec (glasali : Nat) (liste : List Lista) (mandati : List Nat) (i : Nat)
    (h : sledeci glasali liste mandati = some i) :
    i < liste.length ∧ podoban glasali liste mandati i = true := by
  unfold sledeci at h
  apply foldl_best_mem
    (fun k => k < liste.length ∧ podoban glasali liste mandati k = true)
    (fun a b => bolji glasali liste[a]! mandati[a]! liste[b]! mandati[b]!)
    ((List.range liste.length).filter (podoban glasali liste mandati))
    none
    (fun _ hnone => nomatch hnone)
    (fun x hx => by
      simp only [List.mem_filter, List.mem_range] at hx
      exact hx)
    i h

private theorem dodeliJedan_length (glasali : Nat) (liste : List Lista) (mandati : List Nat) :
    (dodeliJedan glasali liste mandati).length = mandati.length := by
  unfold dodeliJedan
  cases h : sledeci glasali liste mandati with
  | none => rfl
  | some i => simp

private theorem raspodelaKoraci_length (k glasali : Nat) (liste : List Lista) (mandati : List Nat) :
    (raspodelaKoraci k glasali liste mandati).length = mandati.length := by
  induction k generalizing mandati with
  | zero => rfl
  | succ n ih =>
    simp [raspodelaKoraci, ih, dodeliJedan_length]

/-- Dužina izlaznog niza mandata uvek odgovara broju izbornih lista. -/
theorem raspodela_length (ukupno glasali : Nat) (liste : List Lista) :
    (raspodela ukupno glasali liste).length = liste.length := by
  simp [raspodela, raspodelaKoraci_length]

private theorem sum_set_add_one (xs : List Nat) (i : Nat) (hi : i < xs.length) :
    (xs.set i (xs[i]! + 1)).sum = xs.sum + 1 := by
  induction xs generalizing i with
  | nil => simp at hi
  | cons x xs ih =>
    cases i with
    | zero =>
      simp [List.set, List.sum_cons]
      omega
    | succ j =>
      simp only [List.length_cons] at hi
      have hj : j < xs.length := by omega
      have hget : (x :: xs)[j + 1]! = xs[j]! := by
        simp [getElem!_pos, hj]
      simp only [List.set_cons_succ, List.sum_cons, hget, ih j hj]
      omega

private theorem dodeliJedan_sum_le (glasali : Nat) (liste : List Lista) (mandati : List Nat)
    (hlen : mandati.length = liste.length) :
    (dodeliJedan glasali liste mandati).sum ≤ mandati.sum + 1 := by
  unfold dodeliJedan
  cases h : sledeci glasali liste mandati with
  | none =>
    dsimp only
    omega
  | some i =>
    dsimp only
    have ⟨hi, _⟩ := sledeci_spec glasali liste mandati i h
    have him : i < mandati.length := hlen ▸ hi
    rw [sum_set_add_one mandati i him]
    exact Nat.le_refl _

private theorem raspodelaKoraci_sum_le (k glasali : Nat) (liste : List Lista) (mandati : List Nat)
    (hlen : mandati.length = liste.length) :
    (raspodelaKoraci k glasali liste mandati).sum ≤ mandati.sum + k := by
  induction k generalizing mandati with
  | zero => simp [raspodelaKoraci]
  | succ n ih =>
    have h1 := ih (dodeliJedan glasali liste mandati) (by rw [dodeliJedan_length, hlen])
    have h2 := dodeliJedan_sum_le glasali liste mandati hlen
    simp only [raspodelaKoraci]
    omega

private theorem sum_replicate_zero (n : Nat) : (List.replicate n 0).sum = 0 := by
  induction n with
  | zero => rfl
  | succ k ih => simp [List.replicate_succ, List.sum_cons, ih]

/-- Ukupan broj dodeljenih mandata nikada ne premašuje `ukupno` (npr. 250). -/
theorem raspodela_sum_le (ukupno glasali : Nat) (liste : List Lista) :
    (raspodela ukupno glasali liste).sum ≤ ukupno := by
  unfold raspodela
  have h := raspodelaKoraci_sum_le ukupno glasali liste (List.replicate liste.length 0) (by simp)
  rw [sum_replicate_zero] at h
  omega

private theorem dodeliJedan_postuje_kandidate (glasali : Nat) (liste : List Lista)
    (mandati : List Nat) (hlen : mandati.length = liste.length)
    (hinv : ∀ j, j < liste.length → mandati[j]! ≤ liste[j]!.brojKandidata) :
    ∀ j, j < liste.length →
      (dodeliJedan glasali liste mandati)[j]! ≤ liste[j]!.brojKandidata := by
  intro j hj
  unfold dodeliJedan
  cases h : sledeci glasali liste mandati with
  | none => exact hinv j hj
  | some i =>
    dsimp only
    have ⟨hi, hpod⟩ := sledeci_spec glasali liste mandati i h
    have him : i < mandati.length := hlen ▸ hi
    have hjm : j < mandati.length := hlen ▸ hj
    by_cases hij : i = j
    · subst hij
      have hlt : mandati[i]! < liste[i]!.brojKandidata := by
        unfold podoban at hpod
        simp [List.getElem?_eq_getElem hi, List.getElem?_eq_getElem him] at hpod ⊢
        exact hpod.2
      have hset : (mandati.set i (mandati[i]! + 1))[i]! = mandati[i]! + 1 := by
        simp [getElem!_pos, him]
      rw [hset]
      omega
    · have hset : (mandati.set i (mandati[i]! + 1))[j]! = mandati[j]! := by
        simp [getElem!_pos, hjm, List.getElem_set_ne hij]
      rw [hset]
      exact hinv j hj

private theorem raspodelaKoraci_postuje_kandidate (k glasali : Nat) (liste : List Lista)
    (mandati : List Nat) (hlen : mandati.length = liste.length)
    (hinv : ∀ j, j < liste.length → mandati[j]! ≤ liste[j]!.brojKandidata) :
    ∀ j, j < liste.length →
      (raspodelaKoraci k glasali liste mandati)[j]! ≤ liste[j]!.brojKandidata := by
  induction k generalizing mandati with
  | zero => exact hinv
  | succ n ih =>
    apply ih (dodeliJedan glasali liste mandati)
    · rw [dodeliJedan_length, hlen]
    · exact dodeliJedan_postuje_kandidate glasali liste mandati hlen hinv

/-- **Čl. 129 st. 4:** nijedna lista nikada ne dobije više mandata nego što ima kandidata. -/
theorem raspodela_postuje_kandidate (ukupno glasali : Nat) (liste : List Lista) :
    ∀ j, j < liste.length →
      (raspodela ukupno glasali liste)[j]! ≤ liste[j]!.brojKandidata := by
  apply raspodelaKoraci_postuje_kandidate
  · simp
  · intro j hj
    have hrep : (List.replicate liste.length 0)[j]! = 0 := by
      simp [getElem!_pos, hj]
    omega

private theorem dodeliJedan_neucestvuje_nula (glasali : Nat) (liste : List Lista)
    (mandati : List Nat) (hlen : mandati.length = liste.length)
    (hinv : ∀ j, j < liste.length → ucestvuje glasali liste liste[j]! = false → mandati[j]! = 0) :
    ∀ j, j < liste.length →
      ucestvuje glasali liste liste[j]! = false → (dodeliJedan glasali liste mandati)[j]! = 0 := by
  intro j hj hnu
  unfold dodeliJedan
  cases h : sledeci glasali liste mandati with
  | none => exact hinv j hj hnu
  | some i =>
    dsimp only
    have ⟨hi, hpod⟩ := sledeci_spec glasali liste mandati i h
    have him : i < mandati.length := hlen ▸ hi
    have hjm : j < mandati.length := hlen ▸ hj
    have hij : i ≠ j := by
      intro heq
      subst heq
      unfold podoban at hpod
      simp [List.getElem?_eq_getElem hi, List.getElem?_eq_getElem him] at hpod hnu
      simp [hnu] at hpod
    have hset : (mandati.set i (mandati[i]! + 1))[j]! = mandati[j]! := by
      simp [getElem!_pos, hjm, List.getElem_set_ne hij]
    rw [hset]
    exact hinv j hj hnu

private theorem raspodelaKoraci_neucestvuje_nula (k glasali : Nat) (liste : List Lista)
    (mandati : List Nat) (hlen : mandati.length = liste.length)
    (hinv : ∀ j, j < liste.length → ucestvuje glasali liste liste[j]! = false → mandati[j]! = 0) :
    ∀ j, j < liste.length →
      ucestvuje glasali liste liste[j]! = false →
        (raspodelaKoraci k glasali liste mandati)[j]! = 0 := by
  induction k generalizing mandati with
  | zero => exact hinv
  | succ n ih =>
    apply ih (dodeliJedan glasali liste mandati)
    · rw [dodeliJedan_length, hlen]
    · exact dodeliJedan_neucestvuje_nula glasali liste mandati hlen hinv

/-- **Čl. 128 st. 1:** lista koja ne učestvuje u raspodeli uvek dobija tačno 0 mandata. -/
theorem neucestvujuca_lista_nula_mandata (ukupno glasali : Nat) (liste : List Lista) :
    ∀ j, j < liste.length →
      ucestvuje glasali liste liste[j]! = false →
        (raspodela ukupno glasali liste)[j]! = 0 := by
  apply raspodelaKoraci_neucestvuje_nula
  · simp
  · intro j hj _
    simp [getElem!_pos, hj]

/-! ## Formalni nalazi (paradoksi i pravne praznine) -/

set_option maxRecDepth 4096 in
/-- **Nalaz K-0006 (nemonotonost manjinskog praga, ZINP čl. 140 st. 2):**
Zbog toga što se količnici manjinske liste uvećavaju za +35% samo dok je ispod
3%, manjinska lista koja osvoji **više** glasova i time pređe 3% gubi bonus i
može dobiti **manje** mandata.

Konkretan kontraprimer (100.000 birača koji su glasali, 250 mandata):
- sa 2.999 glasova (< 3%): faktor 135%, dobija **11** mandata;
- sa 3.000 glasova (= 3%): faktor 100%, dobija samo **8** mandata (gubitak 3 mandata
  zbog jednog glasa više!). -/
theorem nemonotonost_manjinskog_praga :
    let glasali := 100_000
    let a : Lista := { naziv := "Lista A", glasovi := 90_000 }
    let mIspod : Lista := { naziv := "Manjinska", glasovi := 2_999, manjinska := true }
    let mIznad : Lista := { naziv := "Manjinska", glasovi := 3_000, manjinska := true }
    mIspod.glasovi < mIznad.glasovi ∧
      (raspodela 250 glasali [a, mIznad])[1]! < (raspodela 250 glasali [a, mIspod])[1]! := by
  decide

set_option maxRecDepth 8192 in
/-- **Nalaz K-0007 (pravna praznina kod izjednačenja, ZINP čl. 129 st. 3):**
Član 129 st. 3 prednost pri jednakim količnicima daje listi sa više glasova, ali
ne uređuje slučaj kada dve ili više lista imaju **i isti količnik i isti broj
glasova**.

Sa tri liste koje imaju po 30.000 glasova (90.000 birača, 250 mandata;
`250 = 3 × 83 + 1`), posle 249 raspodeljenih mandata sve tri liste imaju po 83
mandata i potpuno su izjednačene za **poslednji (250.) mandat** – a konačan
ishod (`84` naspram `83` mandata) zavisi od arbitrarne okolnosti (redosleda
unosa) koju zakon ne propisuje. -/
theorem neresen_poslednji_mandat_menja_ishod :
    let glasali := 90_000
    let a : Lista := { naziv := "Lista A", glasovi := 30_000 }
    let b : Lista := { naziv := "Lista B", glasovi := 30_000 }
    let c : Lista := { naziv := "Lista C", glasovi := 30_000 }
    let posle249 := raspodela 249 glasali [a, b, c]
    posle249 = [83, 83, 83] ∧
      imaNeresenogKandidata glasali [a, b, c] posle249 = true ∧
      (raspodela 250 glasali [a, b, c])[0]! = 84 ∧
      (raspodela 250 glasali [b, c, a])[2]! = 83 := by
  decide

/-! ## Primer (izmišljeni rezultati, služe kao test) -/

def primer : List Lista :=
  [ { naziv := "Lista A", glasovi := 1_500_000 },
    { naziv := "Lista B", glasovi := 900_000 },
    { naziv := "Lista C", glasovi := 400_000 },
    { naziv := "Lista D", glasovi := 100_000 },            -- ispod 3%
    { naziv := "Manjinska lista M", glasovi := 60_000, manjinska := true } ]

def primerGlasali : Nat := 3_700_000

#guard raspodela 250 primerGlasali primer == [131, 78, 34, 0, 7]
#guard (raspodela 250 primerGlasali primer).sum == 250
-- Lista D je ispod cenzusa i ne dobija mandate:
#guard (raspodela 250 primerGlasali primer)[3]! == 0
-- Manjinska lista ispod cenzusa ipak učestvuje (čl. 140 st. 1):
#guard (raspodela 250 primerGlasali primer)[4]! > 0
-- Manjinska lista sa 0 glasova ne dobija mandate ni kad ostale ostanu bez kandidata:
#guard (raspodela 250 1000
          [ { naziv := "A", glasovi := 1000, brojKandidata := 10 },
            { naziv := "M0", glasovi := 0, manjinska := true } ])[1]! == 0
-- Ograničenje brojem kandidata (čl. 129 st. 4):
#guard (raspodela 250 primerGlasali
          (primer.set 2 { naziv := "Lista C", glasovi := 400_000, brojKandidata := 10 }))[2]! == 10

end SerbianLaw.Izbori.Raspodela
