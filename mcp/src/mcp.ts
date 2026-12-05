// MCP server: alati nad korpusom. Svaki zahtev dobija novu instancu
// (stateless, bez Durable Objects).

import { McpServer } from "@modelcontextprotocol/server";
import { z } from "zod";
import * as U from "./upiti";

const UPUTSTVO = `SerbianLaw: strukturisan korpus propisa Republike Srbije (pilot: Ustav i izborni zakoni).
Alati vraćaju tekst odredbi sa citatima (akt, član, stav, tačka, Službeni glasnik, verzija teksta, PIS/ELI veza) i formalne nalaze iz Lean-a.
Server ne tumači propise: odgovor korisniku zasnuj na vraćenim odredbama i uvek navedi citat (polje citat.oznaka i glasnik).
Identifikatori odredbi: <akt>/cl-<član>/st-<stav>/t-<tačka>, npr. zinp/cl-60/st-2; samostalni članovi zakona o izmenama: zinp/izm-47-2026/cl-17.
Akti: ustav-rs, zinp (Zakon o izboru narodnih poslanika), zli (Zakon o lokalnim izborima), zipr (Zakon o izboru predsednika Republike), zjbs (Zakon o jedinstvenom biračkom spisku).
Pretraga prihvata ćirilicu i latinicu, sa ili bez dijakritika. Datumi su u obliku GGGG-MM-DD.
Svaki odgovor ima polje stanje_baze (datum ažuriranja i najnoviji Službeni glasnik u korpusu): kada odgovaraš o važećem pravu, navedi korisniku i to stanje.
${U.NAPOMENA}`;

const adresa = {
  id: z.string().optional().describe("ID odredbe, npr. zinp/cl-60/st-2 ili ustav-rs/cl-52"),
  akt: z.string().optional().describe("ID ili naziv akta (ako nema `id`), npr. zli ili „Zakon o lokalnim izborima“"),
  clan: z.string().optional().describe("Broj člana, npr. 60 ili 22g"),
  stav: z.number().int().positive().optional(),
  tacka: z.number().int().positive().optional(),
};
const datum = z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional().describe("Datum GGGG-MM-DD (podrazumevano danas)");

function odgovor(podaci: unknown) {
  return { content: [{ type: "text" as const, text: JSON.stringify(podaci, null, 1) }] };
}

const samoCitanje = { readOnlyHint: true, openWorldHint: false } as const;

export function napraviServer(env: U.KorpusEnv): McpServer {
  // Svaki odgovor nosi stanje ažurnosti baze (datum i poslednji Sl. glasnik).
  async function bezbedno(fn: () => Promise<unknown>) {
    const stanje = await U.stanje(env.KORPUS);
    try {
      return odgovor({ stanje_baze: stanje, ...(await fn() as object) });
    } catch (e) {
      if (e instanceof U.GreskaUpita) return { ...odgovor({ stanje_baze: stanje, greska: e.kod, poruka: e.message }), isError: true };
      throw e;
    }
  }

  const server = new McpServer({ name: "serbianlaw", version: "0.1.0" }, { instructions: UPUTSTVO });

  server.registerTool(
    "stanje_baze",
    {
      title: "Stanje baze",
      description: "Do kog datuma je baza ažurirana i do kog broja Službenog glasnika (ukupno i po aktu).",
      inputSchema: z.object({}),
      annotations: samoCitanje,
    },
    async () => bezbedno(() => U.stanjeBaze(env)),
  );

  server.registerTool(
    "akti",
    { title: "Akti u korpusu", description: "Spisak propisa u korpusu sa brojevima Službenog glasnika i verzijom teksta.", inputSchema: z.object({}), annotations: samoCitanje },
    async () => bezbedno(() => U.listaAkata(env)),
  );

  server.registerTool(
    "pretrazi",
    {
      title: "Pretraga propisa",
      description:
        "Pretraga stavova po značenju (bge-m3, podrazumevano), po tekstu (FTS, za tačne izraze i brojeve) ili spojeno (hibrid). Vraća citate i isečke; ceo tekst daje procitaj_odredbu.",
      inputSchema: z.object({
        upit: z.string().min(2).max(500).describe("Pitanje ili ključne reči, ćirilicom ili latinicom"),
        akt: z.string().optional().describe("Ograniči na jedan akt (ID ili naziv)"),
        rezim: z.enum(["hibrid", "tekst", "semanticki"]).optional(),
        limit: z.number().int().min(1).max(30).optional(),
      }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.pretrazi(env, a)),
  );

  server.registerTool(
    "procitaj_odredbu",
    {
      title: "Pročitaj odredbu",
      description: "Tekst člana, stava ili tačke sa citatom i podatkom da li tekst iz korpusa važi na dati datum.",
      inputSchema: z.object({ ...adresa, datum }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.procitajOdredbu(env, a)),
  );

  server.registerTool(
    "istorija",
    {
      title: "Istorija propisa",
      description: "Objavljivanja akta u Službenom glasniku, stupanje na snagu, odložena primena i poznate verzije teksta odredbe.",
      inputSchema: z.object(adresa),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.istorija(env, a)),
  );

  server.registerTool(
    "upucivanja",
    {
      title: "Upućivanja",
      description: "Na koje odredbe ova odredba upućuje (odlazna) i koje odredbe upućuju na nju (dolazna).",
      inputSchema: z.object({ ...adresa, smer: z.enum(["odlazna", "dolazna", "oba"]).optional() }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.upucivanja(env, a)),
  );

  server.registerTool(
    "vazi_li",
    {
      title: "Važi li na datum",
      description: "Da li je akt bio na snazi na dati datum i da li tekst iz korpusa važi tog dana (uz odloženu primenu i izvore datuma).",
      inputSchema: z.object({ ...adresa, datum }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.vaziLi(env, a)),
  );

  server.registerTool(
    "pojmovnik",
    {
      title: "Pojmovnik",
      description: "Gde je pojam definisan ili uveden kao skraćenica („u daljem tekstu“), sa citatom.",
      inputSchema: z.object({ pojam: z.string().min(2).max(100), akt: z.string().optional() }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.pojmovnik(env, a)),
  );

  server.registerTool(
    "kolizije",
    {
      title: "Kolizije i nalazi",
      description:
        "Nalazi kompatibilnosti: Lean nalazi (saglasno, razlika, anomalija, praznina, sa teoremom) i heuristički kandidati. Filtrira po odredbi, aktu ili statusu.",
      inputSchema: z.object({ ...adresa, status: z.string().optional() }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.kolizije(env, a)),
  );

  server.registerTool(
    "proveri_formalno",
    {
      title: "Formalna provera",
      description:
        "Da li je odredba formalizovana u Lean-u, koje teoreme se na nju odnose i da li je dokaz vezan za tekst identičan tekstu u korpusu.",
      inputSchema: z.object(adresa),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.proveriFormalno(env, a)),
  );

  return server;
}
