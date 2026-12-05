import SerbianLaw.Osnove.Akt

/-!
# Rokovi za izbore: Ustav vs. izborni zakoni

Vreme se meri u danima od dana raspisivanja izbora (dan 0).

* Ustav čl. 101 st. 1 – narodni poslanici: izbori se raspisuju 90 dana pre
  isteka mandata, „tako da se izbori okončaju u narednih 60 dana“.
* Ustav čl. 109 st. 6 – raspuštanje: okončanje „najkasnije za 60 dana od dana
  raspisivanja“.
* Ustav čl. 114 st. 2 – predsednik Republike: „tako da se izbori okončaju u
  narednih 60 dana, u skladu sa zakonom“.
* ZINP čl. 60 st. 2 – glasanje između 45. i 60. dana.
* ZIPR čl. 10 st. 4 – glasanje između 30. i 60. dana; ZIPR čl. 22 st. 1 –
  ponovno (drugo) glasanje u roku od 15 dana od donošenja rešenja RIK (koje se
  donosi u roku od 3 dana od konačnosti ukupnog izveštaja).
-/

namespace SerbianLaw.Izbori.Rokovi

def ref_ustav101 : Referenca := ref "ustav-rs" "101" 1 "16/2022" (some "ebaa0b4202f2")
def ref_ustav109 : Referenca := ref "ustav-rs" "109" 6 "16/2022" (some "ebb903b5175d")
def ref_ustav114 : Referenca := ref "ustav-rs" "114" 2 "16/2022" (some "50943b7b6b4f")
def ref_zinp60 : Referenca := ref "zinp" "60" 2 "47/2026" (some "beb35c5d6214")
def ref_zipr10 : Referenca := ref "zipr" "10" 4 "47/2026" (some "951f3fd8a0d0")
def ref_zipr22 : Referenca := ref "zipr" "22" 1 "47/2026" (some "064aa5358a3a")

/-- Ustavni rok za okončanje izbora (dani od raspisivanja). -/
def ustavniRok : Nat := 60

/-- ZIPR čl. 22 st. 1: rok za donošenje rešenja RIK o ponavljanju glasanja
(od konačnosti ukupnog izveštaja). -/
def rokResenjaOPonavljanju : Nat := 3

/-- ZIPR čl. 22 st. 1: rok za održavanje ponovnog glasanja (od donošenja rešenja). -/
def rokPonovnogGlasanja : Nat := 15

/-- ZINP čl. 60 st. 2. -/
def zinpDanGlasanjaDozvoljen (d : Nat) : Bool := 45 ≤ d && d ≤ 60

/-- **Saglasnost:** svaki dan glasanja koji dopušta ZINP je u ustavnom roku
(čl. 101 st. 1 i čl. 109 st. 6). -/
theorem zinp60_saglasan_ustav101 (d : Nat) (h : zinpDanGlasanjaDozvoljen d = true) :
    d ≤ ustavniRok := by
  simp [zinpDanGlasanjaDozvoljen] at h
  simp [ustavniRok]; omega

/-- ZIPR čl. 10 st. 4. -/
def ziprDanGlasanjaDozvoljen (d : Nat) : Bool := 30 ≤ d && d ≤ 60

/-- Tok predsedničkih izbora: dan prvog glasanja, opciono vreme do konačnosti
ukupnog izveštaja (u danima posle prvog glasanja), dan donošenja rešenja o
ponovnom glasanju i dan ponovnog glasanja (sve mereno od raspisivanja). -/
structure TokPredsednickihIzbora where
  prvoGlasanje : Nat
  ponovnoGlasanje : Option Nat
  deriving Repr

/-- Detaljniji tok ponovnog glasanja po ZIPR čl. 22 st. 1. -/
structure TokSaResenjem where
  prvoGlasanje : Nat
  /-- Dan kada je ukupan izveštaj postao konačan (od raspisivanja). -/
  danKonacnostiIzvestaja : Nat
  /-- Dan kada je RIK doneo rešenje o ponavljanju glasanja. -/
  danResenja : Nat
  /-- Dan održavanja ponovnog glasanja. -/
  ponovnoGlasanje : Nat
  deriving Repr

/-- Tok koji dopušta ZIPR (čl. 10 st. 4; čl. 22 – ponovno glasanje posle prvog). -/
def ziprDopusta (t : TokPredsednickihIzbora) : Bool :=
  ziprDanGlasanjaDozvoljen t.prvoGlasanje &&
    match t.ponovnoGlasanje with
    | none => true
    | some p => t.prvoGlasanje < p

/-- Tok ponovnog glasanja u skladu sa zakonskim rokovima iz ZIPR čl. 10 st. 4
i čl. 22 st. 1 (rešenje u roku od 3 dana od konačnosti, ponovno glasanje u roku
od 15 dana od rešenja). -/
def ziprDopustaSaResenjem (t : TokSaResenjem) : Bool :=
  ziprDanGlasanjaDozvoljen t.prvoGlasanje &&
    t.prvoGlasanje < t.danKonacnostiIzvestaja &&
    t.danKonacnostiIzvestaja ≤ t.danResenja &&
    t.danResenja ≤ t.danKonacnostiIzvestaja + rokResenjaOPonavljanju &&
    t.danResenja < t.ponovnoGlasanje &&
    t.ponovnoGlasanje ≤ t.danResenja + rokPonovnogGlasanja

/-- Dan kada su izbori okončani – zavisi od **tumačenja** reči „okončaju“. -/
inductive Tumacenje where
  /-- izbori su okončani prvim glasanjem -/
  | prvoGlasanje
  /-- izbori su okončani tek poslednjim (i ponovnim) glasanjem -/
  | poslednjeGlasanje
  deriving DecidableEq, Repr

def danOkoncanja : Tumacenje → TokPredsednickihIzbora → Nat
  | .prvoGlasanje, t => t.prvoGlasanje
  | .poslednjeGlasanje, t => t.ponovnoGlasanje.getD t.prvoGlasanje

def ustav114Ispunjen (tum : Tumacenje) (t : TokPredsednickihIzbora) : Bool :=
  danOkoncanja tum t ≤ ustavniRok

/-- Pod tumačenjem „okončanje = prvo glasanje“ ZIPR je saglasan Ustavu. -/
theorem zipr_saglasan_ustav114_blago (t : TokPredsednickihIzbora)
    (h : ziprDopusta t = true) : ustav114Ispunjen .prvoGlasanje t = true := by
  simp [ziprDopusta, ziprDanGlasanjaDozvoljen] at h
  simp [ustav114Ispunjen, danOkoncanja, ustavniRok]; omega

/-- **Kandidat kolizije:** pod tumačenjem „okončanje = poslednje glasanje“
postoji tok koji ZIPR dopušta (uključujući rokove iz čl. 22 st. 1), a koji
prekoračuje rok iz čl. 114 st. 2 Ustava (prvo glasanje 60. dana, ponovno 74. dana). -/
theorem zipr_moze_prekoraciti_ustav114_strogo :
    ∃ t, ziprDopusta t = true ∧ ustav114Ispunjen .poslednjeGlasanje t = false :=
  ⟨⟨60, some 74⟩, by decide, by decide⟩

/-- Isti kontraprimer potvrđen i sa punim zakonskim rokovima iz ZIPR čl. 22 st. 1
(prvo glasanje 60. dan, konačan izveštaj 63. dan, rešenje 64. dan, ponovno 74. dan). -/
theorem zipr_sa_resenjem_prekoracuje_ustav114 :
    ∃ t : TokSaResenjem, ziprDopustaSaResenjem t = true ∧ t.ponovnoGlasanje > ustavniRok :=
  ⟨⟨60, 63, 64, 74⟩, by decide, by decide⟩

/-- Zakonska gornja granica trajanja drugog kruga po ZIPR čl. 22 st. 1:
ponovno glasanje mora biti najkasnije 18 dana (3 + 15) od konačnosti izveštaja. -/
theorem zipr_gornja_granica_ponovnog (t : TokSaResenjem)
    (h : ziprDopustaSaResenjem t = true) :
    t.ponovnoGlasanje ≤ t.danKonacnostiIzvestaja + rokResenjaOPonavljanju + rokPonovnogGlasanja := by
  simp [ziprDopustaSaResenjem] at h
  omega

/-- Precizniji iskaz: kad god između prvog i ponovnog glasanja protekne bar
`minRazmak` dana (npr. zbog utvrđivanja konačnog izveštaja, rešenja RIK i
određivanja neradnog dana), svako prvo glasanje zakazano posle `60 - minRazmak`
nužno prekoračuje strogi ustavni rok od 60 dana. -/
theorem prvo_glasanje_posle_granice_prekoracuje (d p minRazmak : Nat)
    (hmin : d + minRazmak ≤ p) (hgran : ustavniRok < d + minRazmak) :
    ustav114Ispunjen .poslednjeGlasanje ⟨d, some p⟩ = false := by
  simp [ustav114Ispunjen, danOkoncanja]
  omega

/-- Specijalan slučaj: kad god je prvo glasanje određeno za 60. dan i potrebno je
ponovno glasanje, strogi ustavni rok je nužno prekoračen. -/
theorem ponovno_glasanje_posle_60_dana (p : Nat)
    (h : ziprDopusta ⟨60, some p⟩ = true) :
    ustav114Ispunjen .poslednjeGlasanje ⟨60, some p⟩ = false := by
  simp [ziprDopusta, ziprDanGlasanjaDozvoljen] at h
  simp [ustav114Ispunjen, danOkoncanja, ustavniRok]; omega

end SerbianLaw.Izbori.Rokovi
