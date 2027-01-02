// Integracioni testovi nad pokrenutim Workerom (wrangler dev --env lokalno).
// Pokreće ih skripte/test_lokalno.sh; bez SERBIANLAW_URL se preskaču.
import { beforeAll, describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";

const BASE = process.env.SERBIANLAW_URL;
const KLJUC = process.env.API_KLJUC ?? "";
const KLJUC_MALI = process.env.API_KLJUC_MALI ?? "";
const d = BASE ? describe : describe.skip;

const api = (put: string, kljuc = KLJUC) => fetch(BASE + put, { headers: { authorization: `Bearer ${kljuc}` } });

async function mcp(metod: string, params: unknown = {}) {
  const r = await fetch(BASE + "/mcp", {
    method: "POST",
    headers: { authorization: `Bearer ${KLJUC}`, "content-type": "application/json", accept: "application/json, text/event-stream" },
    body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: metod, params }),
  });
  expect(r.status).toBe(200);
  const t = await r.text();
  const linija = t.split("\n").find((l) => l.startsWith("data: "));
  return JSON.parse(linija ? linija.slice(6) : t);
}

async function alat(ime: string, args: Record<string, unknown>) {
  const r = await mcp("tools/call", { name: ime, arguments: args });
  return { isError: !!r.result.isError, ...JSON.parse(r.result.content[0].text) };
}

d("pristup", () => {
  it("bez ključa: javno do dnevnog plafona za anonimne", async () => {
    // lokalno ANONIMNI_DNEVNI_LIMIT = 5 (wrangler.jsonc, env.lokalno)
    const statusi = [];
    for (let i = 0; i < 6; i++) statusi.push((await fetch(BASE + "/api/v1/stanje")).status);
    expect(statusi).toEqual([200, 200, 200, 200, 200, 429]);
  });
  it("pogrešan ključ: 401", async () => expect((await api("/api/v1/akti", "slk_pogresan")).status).toBe(401));
  it("početna strana je javna i nosi stanje baze", async () => {
    const j = await (await fetch(BASE + "/")).json() as any;
    expect(j.stanje_baze.najnoviji_glasnik).toMatch(/^\d+\/\d{4}$/);
  });
  it("dnevna kvota ključa", async () => {
    const statusi = [];
    for (let i = 0; i < 4; i++) statusi.push((await api("/api/v1/stanje", KLJUC_MALI)).status);
    expect(statusi).toEqual([200, 200, 200, 429]); // limit 3
  });
});

d("CORS (origin sajta iz CORS_ORIGINI)", () => {
  const origin = "http://localhost:4321";
  it("preflight za /mcp bez ključa", async () => {
    const r = await fetch(BASE + "/mcp", { method: "OPTIONS", headers: { origin, "access-control-request-method": "POST" } });
    expect(r.status).toBe(204);
    expect(r.headers.get("access-control-allow-methods")).toContain("POST");
  });
  it("API izlaže zaglavlja stanja baze", async () => {
    const r = await fetch(BASE + "/api/v1/stanje", { headers: { origin, authorization: `Bearer ${KLJUC}` } });
    expect(r.headers.get("access-control-allow-origin")).toBe(origin);
    expect(r.headers.get("access-control-expose-headers")).toContain("x-baza-glasnik");
  });
  it("MCP odgovor nosi CORS zaglavlja", async () => {
    const r = await fetch(BASE + "/mcp", {
      method: "POST",
      headers: { origin, authorization: `Bearer ${KLJUC}`, "content-type": "application/json", accept: "application/json, text/event-stream" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "tools/list", params: {} }),
    });
    expect(r.status).toBe(200);
    expect(r.headers.get("access-control-allow-origin")).toBe(origin);
  });
  it("tuđi origin ne dobija CORS", async () => {
    const r = await fetch(BASE + "/", { headers: { origin: "https://primer.example" } });
    expect(r.headers.get("access-control-allow-origin")).toBeNull();
  });
});

d("MCP", () => {
  it("lista alata", async () => {
    const r = await mcp("tools/list");
    const imena = r.result.tools.map((t: any) => t.name);
    for (const a of ["stanje_baze", "pretrazi", "procitaj_odredbu", "istorija", "upucivanja", "upucivanja_izvodi", "vazi_li", "kolizije", "proveri_formalno", "pojmovnik"])
      expect(imena).toContain(a);
  });
  it("pretraga ćirilicom nalazi Ustav čl. 52", async () => {
    const r = await alat("pretrazi", { upit: "право да бира и буде биран", rezim: "tekst", limit: 10 });
    expect(r.stanje).toMatch(/^Baza ažurirana \d{4}-\d{2}-\d{2}/);
    expect(r.rezultati.map((x: any) => x.citat.id)).toContain("ustav-rs/cl-52/st-1");
  });
  it("pretraga u jednom pozivu: broj potpisa za kandidata za predsednika", async () => {
    // reči „potpis“ nema u ZIPR čl. 14; sinonim „izjave birača“ ga nalazi
    const r = await alat("pretrazi", { upit: "broj potpisa za kandidata za predsednika", rezim: "tekst" });
    const prvi = r.rezultati[0];
    expect(prvi.citat.id).toBe("zipr/cl-14/st-1");
    expect(prvi.tekst).toContain("najmanje 10.000");
    expect(prvi.tacka.id).toBe("zipr/cl-14/st-1/t-3");
    expect(prvi.tacka.oznaka).toBe("Zakon o izboru predsednika Republike, član 14. stav 1. tačka 3)");
    expect(r.vazenje_akata.zipr.status).toBe("na_snazi");
    expect(r.napomena).toBeUndefined();
    expect(prvi.citat.repo_url).toBeUndefined();
  });
  it("isečak stava sa tačkama pokazuje tačku koja odgovara upitu", async () => {
    const r = await alat("pretrazi", { upit: "izjave birača koje podržavaju kandidata za predsednika", rezim: "tekst", ceo_tekst: 0 });
    const x = r.rezultati.find((y: any) => y.citat.id === "zipr/cl-14/st-1");
    expect(x.isecak).toContain("10.000");
    expect(x.tekst).toBeUndefined();
  });
  it("vazi_li: Ustav posle izmene 16/2022 je na snazi", async () => {
    const r = await alat("vazi_li", { akt: "ustav-rs", datum: "2026-12-06" });
    expect(r.status).toBe("na_snazi");
    expect(r.tekst_vazi_od).toBe("2022-02-09");
  });
  it("vazi_li: ZINP posle 47/2026 je na snazi, uz upozorenje o odloženoj primeni", async () => {
    const r = await alat("vazi_li", { akt: "zinp", datum: "2026-12-06" });
    expect(r.status).toBe("na_snazi");
    expect(r.tekst_vazi_od).toBe("2026-05-29");
    expect(r.obrazlozenje).toContain("1. januara 2028");
    const kasnije = await alat("vazi_li", { akt: "zinp", datum: "2028-02-01" });
    expect(kasnije.obrazlozenje).not.toContain("Pažnja");
  });
  it("procitaj_odredbu za ceo član ne ponavlja tekst", async () => {
    const r = await alat("procitaj_odredbu", { id: "ustav-rs/cl-52" });
    expect(r.tekst).toBeUndefined();
    expect(r.stavovi.length).toBeGreaterThan(1);
    expect(r.vazenje.stupanje_na_snagu).toBeUndefined();
  });
  it("pretraga bez dijakritika", async () => {
    const r = await alat("pretrazi", { upit: "rok za raspisivanje izbora", akt: "zinp" });
    expect(r.rezultati.length).toBeGreaterThan(0);
    expect(r.rezultati.every((x: any) => x.citat.akt === "zinp")).toBe(true);
  });
  it("pretrazi: više pravnih pitanja u jednom pozivu, a bez ijednog je jasna greška", async () => {
    const r = await alat("pretrazi", { upiti: ["rok za raspisivanje izbora", "izjave birača"], akt: "zinp", rezim: "tekst" });
    expect(r.pitanja.map((p: any) => p.upit)).toEqual(["rok za raspisivanje izbora", "izjave birača"]);
    for (const p of r.pitanja) expect(p.rezultati.length).toBeGreaterThan(0);
    expect(r.vazenje_akata.zinp).toBeDefined();
    expect((await alat("pretrazi", {})).greska).toBe("neispravan_unos");
  });
  it("procitaj_odredbu po nazivu akta", async () => {
    const r = await alat("procitaj_odredbu", { akt: "Zakon o izboru narodnih poslanika", clan: "60", stav: 2 });
    expect(r.tekst).toContain("45");
    expect(r.citat.oznaka).toBe("Zakon o izboru narodnih poslanika, član 60. stav 2.");
    expect(r.citat.glasnik).toContain("14/2022");
  });
  it("pre stupanja na snagu tekst se ne vraća", async () => {
    const r = await alat("procitaj_odredbu", { id: "zli/cl-3/st-1", datum: "2020-01-01" });
    expect(r.vazenje.status).toBe("akt_nije_bio_na_snazi");
    expect(r.tekst).toBeNull();
  });
  it("član koji amandmani nisu dirali ima poznat tekst i pre 2022, a menjani nema", async () => {
    const isti = await alat("procitaj_odredbu", { id: "ustav-rs/cl-52", datum: "2015-01-01" });
    expect(isti.vazenje).toMatchObject({ status: "na_snazi", tekst_iz_korpusa_vazi: true, tekst_vazi_od: "2006-11-08" });
    const menjan = await alat("vazi_li", { id: "ustav-rs/cl-142", datum: "2015-01-01" });
    expect(menjan).toMatchObject({ status: "tekst_za_datum_nije_u_korpusu", tekst_vazi_od: "2022-02-09" });
    const grupno = await alat("procitaj_odredbu", { ids: ["ustav-rs/cl-52/st-1"], datum: "2015-01-01" });
    expect(grupno.odredbe[0].vazenje.status).toBe("na_snazi");
  });
  it("vazi_li: Ustav na danas", async () => {
    const r = await alat("vazi_li", { id: "ustav-rs/cl-52/st-1" });
    expect(r.akt).toBe("ustav-rs");
  });
  it("nepostojeća odredba je greška alata, ne pad servera", async () => {
    const r = await alat("procitaj_odredbu", { id: "zinp/cl-999" });
    expect(r.isError).toBe(true);
    expect(r.greska).toBe("nije_pronadjeno");
  });
  it("upućivanja: dolazna na Ustav čl. 28", async () => {
    const r = await alat("upucivanja", { id: "ustav-rs/cl-28", smer: "dolazna" });
    expect(r.dolazna.some((u: any) => u.izvor.id === "ustav-rs/cl-202/st-4")).toBe(true);
  });
  it("upucivanja_izvodi: shodna primena drugih zakona u ZIO, izvodi umesto punih tekstova", async () => {
    const r = await alat("upucivanja_izvodi", { akt: "zakon-o-izvrsenju-i-obezbedjenju", samo_shodno: true });
    expect(r.isError).toBe(false);
    const cilj = (c: string) => r.upucivanja.find((g: any) => g.cilj === c);
    expect(cilj("zakon kojim se uređuje parnični postupak").odredbe.map((o: any) => o.id))
      .toEqual(expect.arrayContaining(["zakon-o-izvrsenju-i-obezbedjenju/cl-39/st-1", "zakon-o-izvrsenju-i-obezbedjenju/cl-426/st-1"]));
    expect(cilj("zakon kojim se uređuje naplata sudskih taksi").odredbe[0]).toMatchObject({ id: "zakon-o-izvrsenju-i-obezbedjenju/cl-4/st-4", oznaka: "čl. 4 st. 4", shodno: true });
    expect(r.akt.verzija_teksta).toMatch(/zaključno sa br\./);
    // nijedan izvod nije ceo stav duži od 282 znaka
    expect(r.upucivanja.flatMap((g: any) => g.odredbe).every((o: any) => o.izvod.length <= 282)).toBe(true);
  });
  it("upucivanja_izvodi: jedan član i filter cilja", async () => {
    const r = await alat("upucivanja_izvodi", { akt: "zakon-o-izvrsenju-i-obezbedjenju", clan: "43", cilj: "beležništvo" });
    expect(r.obuhvat).toBe("zakon-o-izvrsenju-i-obezbedjenju/cl-43");
    expect(r.upucivanja.map((g: any) => g.cilj)).toEqual(["zakon kojim se uređuje javno beležništvo"]);
  });
  it("upucivanja_izvodi: bez akta je greška unosa", async () => {
    const r = await alat("upucivanja_izvodi", {});
    expect(r.isError).toBe(true);
    expect(r.greska).toBe("neispravan_unos");
  });
  it("kolizije: K-0006 je anomalija sa teoremom", async () => {
    const r = await alat("kolizije", { id: "zinp/cl-140/st-2" });
    const k = r.nalazi.find((n: any) => n.id === "K-0006");
    expect(k.status).toBe("anomalija");
    expect(k.dokaz).toContain("nemonotonost_manjinskog_praga");
  });
  it("proveri_formalno: ZINP čl. 60 st. 2", async () => {
    const r = await alat("proveri_formalno", { id: "zinp/cl-60/st-2" });
    expect(r.formalizovano).toBe(true);
    expect(r.lean_reference[0].tekst_nepromenjen).toBe(true);
    expect(r.dokazani_nalazi.map((n: any) => n.id)).toContain("K-0004");
  });
  it("pojmovnik", async () => {
    const r = await alat("pojmovnik", { pojam: "локални избори" });
    expect(r.pogoci[0].citat.id).toBe("zli/cl-2/st-2");
  });
  it("istorija ZLI", async () => {
    const r = await alat("istorija", { akt: "zli" });
    expect(r.objavljivanja.map((o: any) => o.glasnik)).toEqual(["14/2022", "35/2024", "47/2026"]);
  });
  it("pretrazi: samostalni članovi se nalaze po broju glasnika (47/2026)", async () => {
    const r = await alat("pretrazi", { upit: "47/2026", akt: "zinp", rezim: "tekst" });
    expect(r.rezultati.map((x: any) => x.citat.id)).toContain("zinp/izm-47-2026/cl-17/st-1");
  });
  it("procitaj_odredbu: grupno čitanje preko ids, verzija i koercija stav", async () => {
    const r = await alat("procitaj_odredbu", { ids: ["ustav-rs/cl-52/st-1", "ustav-rs/cl-109/st-6", "zinp/cl-999"] });
    expect(r.odredbe.length).toBe(3);
    expect(r.odredbe[0].tekst).toContain("punoletan");
    expect(r.odredbe[0].verzija.verzija).toBe("16/2022");
    expect(r.odredbe[1].tekst).toContain("60 dana");
    expect(r.odredbe[2].greska).toBe("nije_pronadjeno");
    expect(r.vazenje_akata["ustav-rs"].status).toBe("na_snazi");
    const s = await alat("procitaj_odredbu", { akt: "zinp", clan: "60", stav: "2" });
    expect(s.tekst).toContain("45");
  });
  it("procitaj_odredbu: stav sa slovom (KZ čl. 112 st. 21a)", async () => {
    const r = await alat("procitaj_odredbu", { akt: "krivicni-zakonik", clan: "112", stav: "21a" });
    expect(r.tekst).toContain("Privredna delatnost");
    expect(r.citat.oznaka).toContain("član 112. stav 21a");
  });
  it("procitaj_odredbu: član iz kog su izmenom obrisani stavovi ima poznat važeći tekst", async () => {
    const id = "pravilnik-o-porezu-na-dodatu-vrednost/izm-71-2026/cl-19";
    const r = await alat("procitaj_odredbu", { id, datum: "2027-01-05" });
    expect(r.vazenje.status).toBe("na_snazi");
    expect(r.stavovi.map((s: any) => s.id)).toEqual([`${id}/st-1`]);
  });
  it("kolizije: MCP podrazumevano vraća Lean nalaze, a izvor=svi i one koje Lean nije potvrdio", async () => {
    const lean = await alat("kolizije", { akt: "zinp" });
    expect(lean.nalazi.length).toBeGreaterThan(0);
    expect(lean.nalazi.every((n: any) => n.izvor === "lean")).toBe(true);
    const svi = await alat("kolizije", { akt: "zinp", izvor: "svi" });
    // kandidati koje Lean nije potvrdio: heuristika ili, kad postoji ocena, llm
    expect(svi.nalazi.some((n: any) => n.izvor === "heuristika" || n.izvor === "llm")).toBe(true);
    // izvor=llm: samo LLM ocene, i to bez parova ocenjenih kao „nije ista materija“
    const llm = await alat("kolizije", { akt: "zinp", izvor: "llm" });
    expect(llm.nalazi.length).toBeGreaterThan(0);
    expect(llm.nalazi.every((n: any) => n.izvor === "llm")).toBe(true);
    expect(llm.nalazi.every((n: any) => ["llmKolizija", "llmRazlika", "llmZastarela"].includes(n.status))).toBe(true);
    const ids = llm.nalazi.map((n: any) => n.id);
    expect(ids).toContain("H-138f6fdb"); // Ustav čl. 101 i ZINP čl. 60: razlika-dopustena
    expect(ids).not.toContain("H-e5259e6e"); // ZINP i ZIPR čl. 3: nije ista materija
    expect(svi.nalazi.map((n: any) => n.id)).not.toContain("H-e5259e6e");
  });
  it("kolizije: podzakonski akt ↔ zakon je u podrazumevanom odgovoru, sa citatima i pravilom", async () => {
    const r = await alat("kolizije", { id: "zakon-o-javnom-tuzilastvu/cl-111/st-4" });
    const k = r.nalazi.find((n: any) => n.id === "H-5070ad88");
    expect(k.status).toBe("llmKolizija");
    expect(k.opis).toContain("lex superior");
    expect(k.opis).toContain("Lean: dokazano je da 9 dana dopušta viša odredba, a niža ne.");
    expect(k.odredbe.map((o: any) => o.uloga)).toEqual(["visa", "niza"]);
    expect(k.odredbe[1].citat.oznaka).toContain("član 62. stav 1.");
    const poStatusu = await alat("kolizije", { status: "llmKolizija" });
    expect(poStatusu.nalazi.length).toBeGreaterThan(10);
    expect(poStatusu.nalazi.every((n: any) => n.status === "llmKolizija")).toBe(true);
  });
  it("proveri_formalno: radi i na nivou celog akta", async () => {
    const r = await alat("proveri_formalno", { akt: "zinp" });
    expect(r.akt).toBe("zinp");
    expect(r.formalizovano).toBe(true);
    expect(r.dokazani_nalazi.map((n: any) => n.id)).toContain("K-0006");
  });
  it("pretrazi: iscrpna tekstualna pretraga sa limit=50 i ceo_tekst=0 (uz ceo_tekst>0 plafon 30)", async () => {
    const r = await alat("pretrazi", { upit: "shodno", rezim: "tekst", limit: 50, ceo_tekst: 0 });
    expect(r.rezultati.length).toBeGreaterThan(5);
    expect(r.rezultati.every((x: any) => x.tekst === undefined && typeof x.isecak === "string")).toBe(true);
    const r30 = await alat("pretrazi", { upit: "izbori", rezim: "tekst", limit: 50, ceo_tekst: 1 });
    expect(r30.rezultati.length).toBeLessThanOrEqual(30);
  });
});

d("semantička pretraga iz D1 (test vektori)", () => {
  // test vektori: upit identičan tekstu stava daje isti vektor, pa mora biti prvi
  // čita se tek u testu: describe.skip i dalje izvršava telo pri prikupljanju
  // stavovi.jsonl celog korpusa je veći od najdužeg stringa u Node-u (~512 MB): čita se jednom kao
  // Buffer, a u tekst i JSON se pretvara samo red sa traženim ID-jem
  let fajl: Buffer | undefined;
  const stav = (id: string) => {
    fajl ??= readFileSync(new URL("../build/stavovi.jsonl", import.meta.url));
    const kljuc = JSON.stringify(id);
    for (let m = fajl.indexOf(kljuc); m >= 0; m = fajl.indexOf(kljuc, m + 1)) {
      const kraj = fajl.indexOf("\n", m);
      const red = JSON.parse(fajl.toString("utf8", fajl.lastIndexOf("\n", m) + 1, kraj < 0 ? fajl.length : kraj));
      if (red.odredba_id === id) return red;
    }
  };
  // prvi semantički upit u izolatu učitava ceo indeks (660 hiljada vektora iz R2 ili D1); to se ne
  // meri u 5 s pojedinačnog testa, nego jednom ovde, sa dužim rokom
  beforeAll(async () => {
    await alat("pretrazi", { upit: "zagrevanje indeksa", rezim: "semanticki", limit: 1 });
  }, 120_000);
  it("tačan pogodak je prvi, izvor je d1", async () => {
    const s = stav("zinp/cl-60/st-2");
    const r = await alat("pretrazi", { upit: s.tekst, rezim: "semanticki", limit: 5 });
    expect(r.semantika).toBe("d1");
    expect(r.rezultati[0].citat.id).toBe("zinp/cl-60/st-2");
  }, 30_000); // prvi semantički upit hladno učitava vektore iz lokalnog D1; na CI-u je prešao 5 s
  it("indeks se čita iz R2 (test_lokalno.sh ga stavlja u lokalni R2), sa istim pogotkom", async () => {
    const s = stav("zinp/cl-60/st-2");
    const j = await (await api(`/api/v1/pretraga?q=${encodeURIComponent(s.tekst.slice(0, 400))}&rezim=semanticki&limit=5`)).json() as any;
    expect(j.vektorski_indeks).toBe("r2");
  });
  it("filter akta (i za akt sa manje stavova od broja kandidata)", async () => {
    const s = stav("zinp/cl-60/st-2");
    for (const akt of ["zli", "zipr", "zjbs"]) {
      const r = await alat("pretrazi", { upit: s.tekst, rezim: "semanticki", akt, limit: 30 });
      expect(r.rezultati.length, akt).toBeGreaterThan(0);
      expect(r.rezultati.every((x: any) => x.citat.akt === akt), akt).toBe(true);
    }
  }, 30_000);
  it("API: vektori=vectorize bez Vectorize-a daje napomenu, ne grešku", async () => {
    const j = await (await api("/api/v1/pretraga?q=izbori&vektori=vectorize")).json() as any;
    expect(j.napomene.join(" ")).toContain("Semantička pretraga nije dostupna");
  });
});

d("JSON API", () => {
  it("stanje", async () => {
    const r = await api("/api/v1/stanje");
    expect(r.headers.get("x-baza-glasnik")).toMatch(/\d+\/\d{4}/);
    const j = await r.json() as any;
    expect(j.akti.length).toBeGreaterThan(0);
  });
  it("odredba i 404", async () => {
    const r = await api("/api/v1/odredba?id=ustav-rs/cl-1");
    expect(r.status).toBe(200);
    const j = await r.json() as any;
    const citat = j.citat ?? j.odredba?.citat ?? j;
    expect(citat.pis_url).toMatch(/^https:\/\/pravno-informacioni-sistem\.rs\/viewAct\//);
    expect(citat.eli).toMatch(/^\/eli\/rep\/sgrs\//);
    expect((await api("/api/v1/odredba?id=ustav-rs/cl-9999")).status).toBe(404);
    expect((await api("/api/v1/odredba?id=ustav-rs/cl-1&datum=juce")).status).toBe(400);
  });
  it("pretraga, nalazi, formalno, upućivanja, istorija, pojmovi, vazi", async () => {
    for (const p of ["pretraga?q=birački+spisak", "nalazi?status=anomalija", "formalno?id=zinp/cl-128/st-1",
      "upucivanja?id=zjbs/cl-22d/st-7", "upucivanja-izvodi?akt=zli&samo_shodno=1", "istorija?akt=ustav-rs", "pojmovi?q=koalicija", "vazi?akt=zinp&datum=2027-06-01"])
      expect((await api("/api/v1/" + p)).status, p).toBe(200);
  });
  it("razlika traži postojeće verzije", async () => {
    expect((await api("/api/v1/razlika?id=zinp/cl-60/st-2&od=14/2022&do=47/2026")).status).toBe(404);
  });
});
