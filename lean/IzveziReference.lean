import Lean
import SerbianLaw

/-!
# Izvoz referenci i registra akata iz kompajliranog Lean okruženja

Umesto parsiranja `.lean` fajlova regularnim izrazima, ovaj izvršni alat čita
kompajlirano okruženje modula `SerbianLaw`, pronalazi sve definicije tipa
`SerbianLaw.Referenca` (bez obzira da li su nastale putem `ref`, `refT`,
`refIzm` ili direktne strukture `{ akt := ... }`), kao i registar `Akti.svi`
i registar nalaza `Kolizije.nalazi`, i ispisuje ih kao JSON na standardni izlaz za `alati/proveri_reference.py`.
-/

open Lean SerbianLaw

private def optStrToJson : Option String → Json
  | none => Json.null
  | some s => Json.str s

private def refToJson (ime : Name) (r : Referenca) : Json :=
  Json.mkObj [
    ("ime", Json.str ime.toString),
    ("akt", Json.str r.akt),
    ("clan", Json.str r.clan),
    ("stav", Json.num r.stav),
    ("tacka", Json.num r.tacka),
    ("verzija", Json.str r.verzija),
    ("samostalniGlasnik", optStrToJson r.samostalniGlasnik),
    ("tekstHash", optStrToJson r.tekstHash)
  ]

private def aktToJson (a : Akt) : Json :=
  Json.mkObj [
    ("id", Json.str a.id),
    ("naziv", Json.str a.naziv),
    ("glasnici", Json.arr (a.glasnici.map (fun g => Json.str g.toString)).toArray),
    ("verzija", optStrToJson (a.verzija.map Glasnik.toString)),
    ("datumiObjave", Json.arr (a.objave.map (fun o => optStrToJson (o.datum.map Datum.toString))).toArray)
  ]

/-- Referenca bez imena definicije (za predmet nalaza). -/
private def refPolja (r : Referenca) : Json :=
  Json.mkObj [
    ("akt", Json.str r.akt),
    ("clan", Json.str r.clan),
    ("stav", Json.num r.stav),
    ("tacka", Json.num r.tacka),
    ("verzija", Json.str r.verzija),
    ("samostalniGlasnik", optStrToJson r.samostalniGlasnik),
    ("tekstHash", optStrToJson r.tekstHash)
  ]

private def statusNalaza : Kolizije.Status → String
  | .saglasno => "saglasno"
  | .razlikaDopustena => "razlikaDopustena"
  | .kandidatZaOcenu => "kandidatZaOcenu"
  | .kolizija => "kolizija"
  | .anomalija => "anomalija"
  | .pravnaPraznina => "pravnaPraznina"

private def predmetToJson : Kolizije.PredmetNalaza → Json
  | .vertikalni visa niza =>
      Json.mkObj [("vrsta", Json.str "vertikalni"), ("visa", refPolja visa), ("niza", refPolja niza)]
  | .horizontalni prva druga =>
      Json.mkObj [("vrsta", Json.str "horizontalni"), ("prva", refPolja prva), ("druga", refPolja druga)]
  | .unutrasnji odredbe =>
      Json.mkObj [("vrsta", Json.str "unutrasnji"), ("odredbe", Json.arr (odredbe.map refPolja).toArray)]

/-- Nalaz iz registra `Kolizije.nalazi` (ulaz za indeks MCP servera). -/
private def nalazToJson (n : Kolizije.Nalaz) : Json :=
  Json.mkObj [
    ("id", Json.str n.id),
    ("status", Json.str (statusNalaza n.status)),
    ("opis", Json.str n.opis),
    ("dokaz", Json.str n.dokaz.toString),
    ("predmet", predmetToJson n.predmet)
  ]

unsafe def main : IO Unit := do
  initSearchPath (← findSysroot)
  enableInitializersExecution
  let env ← importModules #[{ module := `SerbianLaw }] {} (loadExts := true)
  let refType := mkConst ``SerbianLaw.Referenca
  let mut imena : Array Name := #[]
  for (name, cinfo) in env.constants.fold (init := #[]) (fun acc n c => acc.push (n, c)) do
    if name.getRoot == `SerbianLaw && !name.isInternal &&
        !(name.toString.startsWith "SerbianLaw.inst") && cinfo.type == refType then
      imena := imena.push name
  imena := imena.qsort (fun a b => a.toString < b.toString)
  let mut refsJson : Array Json := #[]
  for name in imena do
    match env.evalConstCheck Referenca {} ``SerbianLaw.Referenca name with
    | .ok r => refsJson := refsJson.push (refToJson name r)
    | .error err => throw <| IO.userError s!"Greška pri evaluaciji {name}: {err}"
  let aktiJson := (Akti.svi.map aktToJson).toArray
  let out := Json.mkObj [
    ("reference", Json.arr refsJson),
    ("akti", Json.arr aktiJson),
    ("nalazi", Json.arr (Kolizije.nalazi.map nalazToJson).toArray)
  ]
  IO.println out.pretty
