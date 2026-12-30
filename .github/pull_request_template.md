## Šta i zašto

## Ažuriranje korpusa (ako PR menja `propisi/`)

- [ ] Ponovna obrada izvornih tekstova (`alati/ingest.py`) i `alati/proveri_korpus.py`
- [ ] Kandidati kolizija osveženi: `python3 alati/kandidati_kolizija.py && python3 alati/kandidati_korpus.py && python3 alati/kandidati_podzakonski.py`
- [ ] **LLM ocena kolizija urađena lokalno** (`/oceni-kolizije` u Claude sesiji, `.claude/commands/oceni-kolizije.md`); `python3 alati/oceni_kandidate.py stanje` kaže 0 koji čekaju ocenu
- [ ] `python3 alati/proveri_reference.py` (Lean reference nisu zastarele)

## Provera
