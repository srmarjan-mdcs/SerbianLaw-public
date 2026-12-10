# Šablon: lokalna provera predloga zakona (Lean 4)

Minimalan Lean 4 projekat koji uvozi biblioteku `SerbianLaw` direktno sa
GitHub-a i proverava usklađenost vašeg predloga zakona **potpuno lokalno** —
tekst nacrta ne napušta vaš računar.

## Kako pokrenuti

1. Instalirajte Lean 4 preko [elan-a](https://github.com/leanprover/elan).
2. Kopirajte ovaj folder (`sablon-predlog/`) na svoj računar.
3. U tom folderu pokrenite:
   ```bash
   lake build
   ```
   Prvo pokretanje preuzima `SerbianLaw` (`lean/` podfolder) i kompajlira ga
   za nekoliko sekundi (nema spoljnih zavisnosti).

## Kako koristiti sa AI asistentom i Lawgika MCP serverom

1. Povežite svog AI asistenta (Claude Code, Cursor, VS Code, ChatGPT…) na
   javni Lawgika MCP server — tačna adresa i podešavanje po klijentu nalaze se
   na strani [lawgika.pages.dev/mcp/](https://lawgika.pages.dev/mcp/).
2. Zamolite asistenta da preko MCP alata (`pretrazi`, `upucivanja`,
   `proveri_formalno`, `kolizije`) pronađe relevantne odredbe Ustava i važećih
   zakona i njihove postojeće Lean definicije.
3. Unesite formalizaciju spornih odredbi svog predloga u `Predlog.lean` i
   pokrenite `lake build`. Proverite izlaz `#print axioms` — dokazi ne smeju
   sadržati `sorryAx`.

Detaljno uputstvo: [docs/provera-predloga-lokalno.md](../docs/provera-predloga-lokalno.md).
