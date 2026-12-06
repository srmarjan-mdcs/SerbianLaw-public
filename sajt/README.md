# Sajt za pregled propisa

Statički sajt (Cloudflare Pages) za „ljudsko“ pregledanje korpusa: propisi po
članovima sa stalnim linkom na svaki član, stav i tačku, pretraga po rečima i po
smislu, tekst na izabrani dan, poređenje verzija, upućivanja, nalazi
usklađenosti sa citatima i Lean dokazom i nedeljni pregled „Šta je novo“ sa RSS-om.
Na vrhu svake strane stoje datum ažuriranja baze i poslednji obrađeni broj
„Službenog glasnika RS“. Izgled je prilagođen i mobilnom pregledaču.

Maketa izgleda: <https://claude.ai/artifact/RY4wttDEij9MJnUNQKaxWq>

## Kako radi

```
pregledač ── statika (HTML po aktu, nalazi, novo, RSS)      ← sajt/izgradi.py iz korpusa
         └── /api/v1/* ── Pages funkcija ──service binding──▶ Worker serbianlaw-mcp (D1)
                           + ključ sajta (tajna SAJT_KLJUC)
                           + IP posetioca (x-sajt-ip) za limit
                           + keš na ivici 10 min
```

* **Statika** se pravi iz iste baze kao MCP server (`mcp/build/korpus.sqlite`),
  pa su tekst, citati, upućivanja, nalazi i verzije isti kao u API-ju. Tekst na
  dan i poređenje verzija rade u pregledaču (ista pravila kao `vazi_li` i
  `razlika` u `mcp/src/upiti.ts`).
* **Pretraga** ide preko `/api/v1/pretraga`. Ako API nije dostupan, pregledač
  pretražuje po rečima nad `pretraga.json` (pravi se dok je korpus manji od 4 MB)
  i to jasno napiše.
* **Ključ se ne izlaže**: pregledač zove samo `/api/v1/*` na istom domenu.
  Funkcija (`functions/api/v1/[[ruta]].ts`) propušta samo GET rute za čitanje,
  dodaje ključ sa id-jem `sajt` i zove Worker interno. Worker za taj ključ
  računa limit po posetiocu (`RL_SAJT`, 30/min po IP-u) umesto po ključu, a
  dnevna kvota ključa i globalni plafon ostaju kao za ostale ključeve.
* **Šta je novo** se pravi iz git istorije: kada je akt dodat, kada je prvi put
  upisan novi broj Sl. glasnika u `meta.json` i kada je objavljen nalaz. Datum je
  dan obrade u bazi.

## Lokalno

```bash
python3 sajt/izgradi.py                          # sajt/dist
python3 -m http.server -d sajt/dist 8765         # samo statika (pretraga pada na rezervnu)
python3 -m unittest testovi.test_sajt -v
```

Sa pravim API-jem: pokrenuti Worker (`cd mcp && npm run dev:lokalno`, ključ sa
id-jem `sajt` iz `npm run kljuc -- sajt 10000`), pa

```bash
cd sajt
npx wrangler pages dev dist --binding API_URL=http://localhost:8787 --binding SAJT_KLJUC=slk_...
```

Ime sajta je promenljiva `NAZIV_SAJTA` pri izgradnji (podrazumevano `Lawgika`, npr. `NAZIV_SAJTA=SerbianLaw`),
a javna adresa `ADRESA_SAJTA` (za RSS i kanonske linkove). Adresa MCP servera za
uputstvo na `/mcp/` je repo promenljiva `MCP_ADRESA` (npr. `https://serbianlaw-mcp.<nalog>.workers.dev/mcp`).

## Deploy (jednokratno, pa automatski)

```bash
cd mcp && npm run kljuc -- sajt 20000              # ključ sajta; izvršiti ispisanu komandu sa --remote
npx wrangler pages project create serbianlaw --production-branch main
cd ../sajt && npx wrangler pages secret put SAJT_KLJUC --project-name serbianlaw
```

Zatim Worker ponovo deploy-ovati (novi limit `RL_SAJT`), a sajt se objavljuje
workflow-om **Sajt deploy** (ručno ili posle izmene korpusa na `main`). API
token treba i dozvolu *Cloudflare Pages: Edit*. Pages je na besplatnom planu;
zahtevi funkcije se računaju u Workers kvotu naloga, a keš na ivici ih smanjuje.
