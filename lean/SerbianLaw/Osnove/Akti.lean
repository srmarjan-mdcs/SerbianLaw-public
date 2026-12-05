import SerbianLaw.Osnove.Akt

/-!
# Registar akata u pilotu

Identifikatori, brojevi Službenog glasnika i datumi objave odgovaraju fajlovima
`propisi/**/meta.json` (`none` gde datum u `meta.json` još nije unet). Usklađenost se proverava u CI (`alati/proveri_korpus.py`
i `lake exe izvezi-reference`).
-/

namespace SerbianLaw.Akti

def ustav : Akt :=
  { id := "ustav-rs", naziv := "Ustav Republike Srbije", polozaj := .ustav,
    objave := [⟨Glasnik.rs 98 2006, some ⟨2006, 11, 10⟩⟩,
               ⟨Glasnik.rs 115 2021, some ⟨2021, 11, 30⟩⟩,
               ⟨Glasnik.rs 16 2022, some ⟨2022, 2, 9⟩⟩] }

def zinp : Akt :=
  { id := "zinp", naziv := "Zakon o izboru narodnih poslanika", polozaj := .zakon,
    objave := [⟨Glasnik.rs 14 2022, some ⟨2022, 2, 4⟩⟩, ⟨Glasnik.rs 47 2026, none⟩] }

def zli : Akt :=
  { id := "zli", naziv := "Zakon o lokalnim izborima", polozaj := .zakon,
    objave := [⟨Glasnik.rs 14 2022, some ⟨2022, 2, 4⟩⟩, ⟨Glasnik.rs 35 2024, none⟩, ⟨Glasnik.rs 47 2026, none⟩] }

def zipr : Akt :=
  { id := "zipr", naziv := "Zakon o izboru predsednika Republike", polozaj := .zakon,
    objave := [⟨Glasnik.rs 14 2022, some ⟨2022, 2, 4⟩⟩, ⟨Glasnik.rs 47 2026, none⟩] }

def zjbs : Akt :=
  { id := "zjbs", naziv := "Zakon o jedinstvenom biračkom spisku", polozaj := .zakon,
    objave := [⟨Glasnik.rs 104 2009, none⟩, ⟨Glasnik.rs 99 2011, none⟩, ⟨Glasnik.rs 44 2024, none⟩, ⟨Glasnik.rs 96 2025, none⟩] }

def svi : List Akt := [ustav, zinp, zli, zipr, zjbs]

-- Uneti datumi objave su ispravni.
#guard svi.all (·.objave.all (fun o => o.datum.all Datum.ispravan))

end SerbianLaw.Akti
