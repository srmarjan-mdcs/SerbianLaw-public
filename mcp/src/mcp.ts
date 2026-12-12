// MCP server: alati nad korpusom. Svaki zahtev dobija novu instancu
// (stateless, bez Durable Objects).

import { McpServer } from "@modelcontextprotocol/server";
import { z } from "zod";
import * as U from "./upiti";
import { sazmi } from "./sazmi";

const UPUTSTVO = `SerbianLaw: propisi Republike Srbije (pilot: Ustav i izborni zakoni) sa citatima do člana/stava/tačke.
Odgovor zasnuj na vraćenim odredbama i navedi citat (oznaka i glasnik). Server ne tumači propise.
Obično je dovoljan jedan poziv: pretrazi vraća ceo tekst najboljih stavova, tačku koja odgovara upitu i važenje akata. Za iscrpno nabrajanje koristi rezim="tekst", ceo_tekst=0, limit=50. Za čitanje više članova odjednom prosledi procitaj_odredbu({ ids: [...] }).
ID odredbe: <akt>/cl-<član>/st-<stav>/t-<tačka> (npr. zinp/cl-60/st-2); član zakona o izmenama: zinp/izm-47-2026/cl-17.
Akti: ustav-rs, zinp (izbor narodnih poslanika), zli (lokalni izbori), zipr (izbor predsednika Republike), zjbs (jedinstveni birački spisak).
Datumi GGGG-MM-DD. Polje stanje kaže dokle je baza ažurna; pomeni ga kad odgovaraš o važećem pravu.
${U.NAPOMENA}`;

const adresa = {
  id: z.string().optional().describe("ID odredbe, npr. zipr/cl-14/st-1"),
  akt: z.string().optional().describe("ID ili naziv akta, ako nema id"),
  clan: z.string().optional(),
  stav: z.coerce.number().int().min(1).max(999).optional(),
  tacka: z.coerce.number().int().min(1).max(999).optional(),
};
const datum = z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional().describe("podrazumevano danas");

function odgovor(podaci: unknown) {
  return { content: [{ type: "text" as const, text: JSON.stringify(podaci) }] };
}

const samoCitanje = { readOnlyHint: true, openWorldHint: false } as const;

export function napraviServer(env: U.KorpusEnv): McpServer {
  // Svaki odgovor nosi stanje ažurnosti baze (datum i poslednji Sl. glasnik).
  async function bezbedno(fn: () => Promise<unknown>, izostavi?: ReadonlySet<string>) {
    const stanje = (await U.stanje(env.KORPUS)).opis;
    try {
      return odgovor({ stanje, ...(sazmi(await fn(), izostavi) as object) });
    } catch (e) {
      if (e instanceof U.GreskaUpita) return { ...odgovor({ stanje, greska: e.kod, poruka: e.message }), isError: true };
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
        "Pretraga stavova po značenju (podrazumevano), po tekstu (rezim=tekst, za tačne izraze, brojeve i iscrpno nabrajanje uz ceo_tekst=0, limit=50) ili hibrid. " +
        "Za prva 3 rezultata vraća ceo tekst stava, za ostale isečak; uz stav sa tačkama i tačku koja odgovara upitu; uz to važenje svakog akta na datum.",
      inputSchema: z.object({
        upit: z.string().min(2).max(500).describe("Pitanje ili ključne reči"),
        akt: z.string().optional().describe("Samo jedan akt"),
        rezim: z.enum(["hibrid", "tekst", "semanticki"]).optional(),
        limit: z.coerce.number().int().min(1).max(50).optional().describe("podrazumevano 8 (do 50 za iscrpnu pretragu)"),
        ceo_tekst: z.coerce.number().int().min(0).max(10).optional().describe("Za koliko prvih rezultata ceo tekst (podrazumevano 3)"),
        datum,
      }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.pretrazi(env, { limit: 8, ceo_tekst: 3, ...a, vazenje: true })),
  );

  server.registerTool(
    "procitaj_odredbu",
    {
      title: "Pročitaj odredbu",
      description: "Tekst člana, stava ili tačke sa citatom i važenjem na datum. Za više odredbi odjednom prosledi `ids` (do 15).",
      inputSchema: z.object({
        ...adresa,
        ids: z.array(z.string()).min(1).max(15).optional().describe("Više ID-jeva odjednom, npr. ['ustav-rs/cl-109', 'ustav-rs/cl-130']"),
        datum,
      }),
      annotations: samoCitanje,
    },
    // spisak svih objavljivanja daju istorija i vazi_li
    async (a) => bezbedno(async () => {
      if (a.ids?.length) return U.procitajOdredbe(env, { ids: a.ids, datum: a.datum });
      const r = await U.procitajOdredbu(env, a);
      // za član je tekst isti kao spoj stavova: ne šalji ga dvaput
      return r.stavovi?.length ? { ...r, tekst: undefined } : r;
    }, new Set(["stupanje_na_snagu", "glava"])),
  );

  server.registerTool(
    "istorija",
    {
      title: "Istorija propisa",
      description: "Objavljivanja akta u Sl. glasniku, stupanje na snagu, odložena primena, verzije teksta odredbe.",
      inputSchema: z.object(adresa),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.istorija(env, a)),
  );

  server.registerTool(
    "upucivanja",
    {
      title: "Upućivanja",
      description: "Odlazna i dolazna upućivanja odredbe.",
      inputSchema: z.object({ ...adresa, smer: z.enum(["odlazna", "dolazna", "oba"]).optional() }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.upucivanja(env, a)),
  );

  server.registerTool(
    "vazi_li",
    {
      title: "Važi li na datum",
      description: "Da li akt i tekst iz korpusa važe na datum, sa izvorima datuma i odloženom primenom.",
      inputSchema: z.object({ ...adresa, datum }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.vaziLi(env, a)),
  );

  server.registerTool(
    "pojmovnik",
    {
      title: "Pojmovnik",
      description: "Gde je pojam definisan ili uveden skraćenicom („u daljem tekstu“).",
      inputSchema: z.object({ pojam: z.string().min(2).max(100), akt: z.string().optional() }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.pojmovnik(env, a)),
  );

  server.registerTool(
    "kolizije",
    {
      title: "Kolizije i nalazi",
      description: "Nalazi kompatibilnosti propisa (podrazumevano samo Lean nalazi: saglasno, razlika, anomalija, praznina; izvor='llm' za LLM ocene i 'heuristika' za neocenjene kandidate iz celog korpusa, 'svi' za sve), po odredbi, aktu ili statusu.",
      inputSchema: z.object({
        ...adresa,
        status: z.string().optional(),
        izvor: z.enum(["lean", "llm", "heuristika", "svi"]).optional().describe("podrazumevano lean"),
      }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.kolizije(env, { ...a, izvor: a.izvor ?? "lean" })),
  );

  server.registerTool(
    "proveri_formalno",
    {
      title: "Formalna provera",
      description: "Lean formalizacija odredbe ili celog akta: teoreme i da li je dokaz vezan za aktuelni tekst.",
      inputSchema: z.object(adresa),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.proveriFormalno(env, a)),
  );

  return server;
}
