// MCP server: alati nad korpusom. Svaki zahtev dobija novu instancu
// (stateless, bez Durable Objects).

import { McpServer } from "@modelcontextprotocol/server";
import { z } from "zod";
import * as U from "./upiti";
import { sazmi } from "./sazmi";
import { jeProlaznaGreska } from "./d1";

const UPUTSTVO = `SerbianLaw: važeći propisi Republike Srbije iz svih oblasti (Ustav, zakoni, podzakonski akti, potvrđeni ugovori) sa citatima do člana/stava/tačke.
Odgovor zasnuj na vraćenim odredbama i navedi citat (oznaka i glasnik). Server ne tumači propise.
Opis životne situacije ne šalji doslovno: razloži ga na pravna pitanja jezikom propisa i pošalji ih jednim pozivom, npr. „šef mi ne plaća prekovremeni“ → pretrazi({ upiti: ["najduže trajanje prekovremenog rada nedeljno", "uvećana zarada za prekovremeni rad"] }). Posebno pitaj za rok, izuzetak i kaznu kad su bitni.
Pre zaključka pročitaj ceo član na koji se oslanjaš (procitaj_odredbu): izuzeci i rokovi su često u susednim stavovima. Proveri da li je nađeni propis opšti ili važi samo za posebnu grupu (državni organi, policija, jedna delatnost, jedan poslodavac).
Za jednostavno pitanje je obično dovoljan jedan poziv: pretrazi vraća ceo tekst najboljih stavova, tačku koja odgovara upitu i važenje akata. Za iscrpno nabrajanje koristi rezim="tekst", ceo_tekst=0, limit=50. Za čitanje više članova odjednom prosledi procitaj_odredbu({ ids: [...] }).
ID odredbe: <akt>/cl-<član>/st-<stav>/t-<tačka> (npr. zinp/cl-60/st-2); član zakona o izmenama: zinp/izm-47-2026/cl-17; akt bez članova: <akt>/tac-3/st-1 (tačka), <akt>/odl-II (odeljak), <akt>/tekst.
Kratki ID-jevi: ustav-rs, zinp (izbor narodnih poslanika), zli (lokalni izbori), zipr (izbor predsednika Republike), zjbs (jedinstveni birački spisak); ostali akti imaju ID po nazivu, npr. zakon-o-radu, porodicni-zakon.
Datumi GGGG-MM-DD. Polje stanje kaže dokle je baza ažurna; pomeni ga kad odgovaraš o važećem pravu.
${U.NAPOMENA}`;

const adresa = {
  id: z.string().optional().describe("ID odredbe, npr. zipr/cl-14/st-1"),
  akt: z.string().optional().describe("ID ili naziv akta, ako nema id"),
  clan: z.string().optional(),
  stav: z.union([z.number().int().min(1).max(999), z.string().regex(U.OZNAKA_STAVA)]).optional().describe("broj stava, ili broj sa slovom (npr. \"21a\")"),
  tacka: z.coerce.number().int().min(1).max(999).optional(),
};
const datum = z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional().describe("podrazumevano danas");

function odgovor(podaci: unknown) {
  return { content: [{ type: "text" as const, text: JSON.stringify(podaci) }] };
}

const samoCitanje = { readOnlyHint: true, openWorldHint: false } as const;

export function napraviServer(env: U.KorpusEnv): McpServer {
  // Svaki odgovor nosi stanje ažurnosti baze (datum i poslednji Sl. glasnik).
  async function bezbedno(fn: () => Promise<unknown>, izostavi?: ReadonlySet<string>, alat?: string) {
    let stanje: string | undefined;
    try {
      stanje = (await U.stanje(env.KORPUS)).opis;
      return odgovor({ stanje, ...(sazmi(await fn(), izostavi) as object) });
    } catch (e) {
      if (e instanceof U.GreskaUpita) return { ...odgovor({ stanje, greska: e.kod, poruka: e.message }), isError: true };
      // ostale greške: u log Workera (Observability) i jasna poruka klijentu umesto izuzetka
      console.error(JSON.stringify({ dogadjaj: "greska_alata", alat, greska: String((e as Error)?.message ?? e), stek: (e as Error)?.stack }));
      const prolazna = jeProlaznaGreska(e);
      return {
        ...odgovor({
          stanje,
          greska: prolazna ? "privremeno_nedostupno" : "interna_greska",
          poruka: prolazna
            ? "Baza je trenutno preopterećena ili nedostupna; ponovite isti poziv za nekoliko sekundi."
            : "Interna greška servera; detalji su u logu Workera.",
        }),
        isError: true,
      };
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
    async () => bezbedno(() => U.stanjeBaze(env), undefined, "stanje_baze"),
  );

  server.registerTool(
    "akti",
    { title: "Akti u korpusu", description: "Spisak propisa u korpusu sa brojevima Službenog glasnika i verzijom teksta.", inputSchema: z.object({}), annotations: samoCitanje },
    async () => bezbedno(() => U.listaAkata(env), undefined, "akti"),
  );

  server.registerTool(
    "pretrazi",
    {
      title: "Pretraga propisa",
      description:
        "Pretraga stavova po značenju (podrazumevano), po tekstu (rezim=tekst, za tačne izraze, brojeve i iscrpno nabrajanje uz ceo_tekst=0, limit=50) ili hibrid. " +
        "Za prva 3 rezultata vraća ceo tekst stava, za ostale isečak; uz stav sa tačkama i tačku koja odgovara upitu; uz to važenje svakog akta na datum. " +
        "Za slučaj sa više pravnih pitanja prosledi `upiti` (do 5) umesto `upit`.",
      inputSchema: z.object({
        upit: z.string().min(2).max(500).optional().describe("Jedno pravno pitanje ili ključne reči, jezikom propisa"),
        upiti: z.array(z.string().min(2).max(500)).min(1).max(5).optional().describe("Više pravnih pitanja iz istog slučaja, svako za sebe"),
        akt: z.string().optional().describe("Samo jedan akt"),
        rezim: z.enum(["hibrid", "tekst", "semanticki"]).optional(),
        limit: z.coerce.number().int().min(1).max(50).optional().describe("podrazumevano 8, uz `upiti` 5 po pitanju (do 50 za iscrpnu pretragu)"),
        ceo_tekst: z.coerce.number().int().min(0).max(10).optional().describe("Za koliko prvih rezultata ceo tekst (podrazumevano 3)"),
        datum,
      }),
      annotations: samoCitanje,
    },
    async ({ upit, upiti, ...a }) => bezbedno(async () => {
      if (upiti?.length) return U.pretraziVise(env, { limit: 5, ceo_tekst: 3, ...a, upiti: upit ? [upit, ...upiti] : upiti, vazenje: true });
      if (!upit) throw new U.GreskaUpita("neispravan_unos", "Prosledite `upit` ili `upiti`.");
      return U.pretrazi(env, { limit: 8, ceo_tekst: 3, ...a, upit, vazenje: true });
    }, undefined, "pretrazi"),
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
    }, new Set(["stupanje_na_snagu", "glava"]), "procitaj_odredbu"),
  );

  server.registerTool(
    "istorija",
    {
      title: "Istorija propisa",
      description: "Objavljivanja akta u Sl. glasniku, stupanje na snagu, odložena primena, verzije teksta odredbe.",
      inputSchema: z.object(adresa),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.istorija(env, a), undefined, "istorija"),
  );

  server.registerTool(
    "upucivanja",
    {
      title: "Upućivanja",
      description: "Odlazna i dolazna upućivanja odredbe.",
      inputSchema: z.object({ ...adresa, smer: z.enum(["odlazna", "dolazna", "oba"]).optional() }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.upucivanja(env, a), undefined, "upucivanja"),
  );

  server.registerTool(
    "upucivanja_izvodi",
    {
      title: "Upućivanja na druge propise (izvodi)",
      description:
        "Za pitanja „na koje druge zakone/propise upućuje akt (ili član) i za šta“: kratki izvodi (rečenica sa upućivanjem) grupisani po cilju, " +
        "sa oznakom člana i stava i verzijom teksta, umesto punih tekstova. Obuhvata i opšta upućivanja bez broja člana („zakon kojim se uređuje …“). " +
        "Ceo tekst odredbe daje procitaj_odredbu. Graf upućivanja sa brojem člana (odlazna i dolazna) daje upucivanja.",
      inputSchema: z.object({
        ...adresa,
        samo_shodno: z.boolean().optional().describe("samo shodna primena"),
        cilj: z.string().max(100).optional().describe("deo naziva cilja, npr. „parnični“"),
        limit: z.coerce.number().int().min(1).max(200).optional().describe("podrazumevano 60"),
      }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.upucivanjaIzvodi(env, a), undefined, "upucivanja_izvodi"),
  );

  server.registerTool(
    "vazi_li",
    {
      title: "Važi li na datum",
      description: "Da li akt i tekst iz korpusa važe na datum, sa izvorima datuma i odloženom primenom.",
      inputSchema: z.object({ ...adresa, datum }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.vaziLi(env, a), undefined, "vazi_li"),
  );

  server.registerTool(
    "pojmovnik",
    {
      title: "Pojmovnik",
      description: "Gde je pojam definisan ili uveden skraćenicom („u daljem tekstu“).",
      inputSchema: z.object({ pojam: z.string().min(2).max(100), akt: z.string().optional() }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.pojmovnik(env, a), undefined, "pojmovnik"),
  );

  server.registerTool(
    "kolizije",
    {
      title: "Kolizije i nalazi",
      description: "Nalazi kompatibilnosti propisa (podrazumevano Lean nalazi (saglasno, razlika, anomalija, praznina) i verovatne kolizije po LLM oceni (status llmKolizija), sa citatima obe odredbe i pravilom koje koliziju rešava; izvor='llm' za LLM ocene i 'heuristika' za neocenjene kandidate iz celog korpusa, 'svi' za sve), po odredbi, aktu ili statusu.",
      inputSchema: z.object({
        ...adresa,
        status: z.string().optional(),
        izvor: z.enum(["lean", "llm", "heuristika", "svi"]).optional().describe("podrazumevano: lean i verovatne kolizije; uz status: svi"),
      }),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.kolizije(env, { ...a, izvor: a.izvor ?? (a.status ? "svi" : "osnovno") }), undefined, "kolizije"),
  );

  server.registerTool(
    "proveri_formalno",
    {
      title: "Formalna provera",
      description: "Lean formalizacija odredbe ili celog akta: teoreme i da li je dokaz vezan za aktuelni tekst.",
      inputSchema: z.object(adresa),
      annotations: samoCitanje,
    },
    async (a) => bezbedno(() => U.proveriFormalno(env, a), undefined, "proveri_formalno"),
  );

  return server;
}
