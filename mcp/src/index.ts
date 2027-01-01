// serbianlaw-mcp: remote MCP (POST /mcp) i JSON API (/api/v1/*) nad istom D1 bazom.

import { createMcpHandler } from "agents/mcp/server";
import { napraviServer } from "./mcp";
import { proveriPristup, type PristupEnv } from "./pristup";
import * as U from "./upiti";
import { jeProlaznaGreska } from "./d1";

export interface Env extends U.KorpusEnv, PristupEnv {
  CORS_ORIGINI?: string; // zarezom odvojeni origin-i sajta
}

const JSON_ZAGLAVLJA = { "content-type": "application/json; charset=utf-8" };

function cors(req: Request, env: Env): Record<string, string> {
  const origin = req.headers.get("origin");
  const dozvoljeni = (env.CORS_ORIGINI ?? "").split(",").map((s) => s.trim()).filter(Boolean);
  if (!origin || !dozvoljeni.includes(origin)) return {};
  return {
    "access-control-allow-origin": origin,
    "access-control-allow-headers": "authorization, x-api-key, content-type, accept, mcp-protocol-version, mcp-session-id",
    "access-control-allow-methods": "GET, POST, DELETE, OPTIONS",
    "access-control-expose-headers": "x-baza-azurirana, x-baza-glasnik, x-preostalo-danas, mcp-session-id, www-authenticate, retry-after",
    "access-control-max-age": "86400",
    vary: "origin",
  };
}

function json(podaci: unknown, status = 200, zaglavlja: Record<string, string> = {}): Response {
  return new Response(JSON.stringify(podaci), { status, headers: { ...JSON_ZAGLAVLJA, ...zaglavlja } });
}

function broj(v: string | null): number | undefined {
  if (v === null || v === "") return undefined;
  const n = Number(v);
  if (!Number.isInteger(n) || n <= 0) throw new U.GreskaUpita("neispravan_unos", `Očekivan pozitivan ceo broj, a ne „${v}“.`);
  return n;
}

function oznakaStava(v: string | null): string | undefined {
  if (v === null || v === "") return undefined;
  if (!U.OZNAKA_STAVA.test(v)) throw new U.GreskaUpita("neispravan_unos", `Očekivan broj stava (npr. 2 ili 21a), a ne „${v}“.`);
  return v;
}

function adresa(p: URLSearchParams): U.AdresaOdredbe {
  return {
    id: p.get("id") ?? undefined,
    akt: p.get("akt") ?? undefined,
    clan: p.get("clan") ?? undefined,
    stav: oznakaStava(p.get("stav")),
    tacka: broj(p.get("tacka")),
  };
}

const RUTE: Record<string, (env: Env, p: URLSearchParams) => Promise<unknown>> = {
  stanje: (env) => U.stanjeBaze(env),
  akti: (env) => U.listaAkata(env),
  pretraga: (env, p) => {
    const upit = p.get("q") ?? p.get("upit");
    if (!upit || upit.length < 2) throw new U.GreskaUpita("neispravan_unos", "Parametar `q` je obavezan.");
    const rezim = p.get("rezim") as U.PretragaUlaz["rezim"] | null;
    if (rezim && !["hibrid", "tekst", "semanticki"].includes(rezim)) throw new U.GreskaUpita("neispravan_unos", "rezim: hibrid | tekst | semanticki");
    const vektori = p.get("vektori");
    if (vektori && vektori !== "d1" && vektori !== "vectorize") throw new U.GreskaUpita("neispravan_unos", "vektori: d1 | vectorize");
    return U.pretrazi(env, {
      upit: upit.slice(0, 500), akt: p.get("akt") ?? undefined, rezim: rezim ?? undefined, limit: broj(p.get("limit")),
      semantika: (vektori as U.Semantika | null) ?? undefined,
      ceo_tekst: broj(p.get("ceo_tekst")), vazenje: p.get("vazenje") === "1", datum: p.get("datum") ?? undefined,
    });
  },
  odredba: (env, p) => U.procitajOdredbu(env, { ...adresa(p), datum: p.get("datum") ?? undefined }),
  vazi: (env, p) => U.vaziLi(env, { ...adresa(p), datum: p.get("datum") ?? undefined }),
  istorija: (env, p) => U.istorija(env, adresa(p)),
  razlika: (env, p) => {
    const [id, od, doV] = [p.get("id"), p.get("od"), p.get("do")];
    if (!id || !od || !doV) throw new U.GreskaUpita("neispravan_unos", "Parametri `id`, `od` i `do` (verzije, npr. 35/2024) su obavezni.");
    return U.razlika(env, { id, od, do: doV });
  },
  upucivanja: (env, p) => {
    const smer = p.get("smer") as "odlazna" | "dolazna" | "oba" | null;
    return U.upucivanja(env, { ...adresa(p), smer: smer ?? undefined });
  },
  "upucivanja-izvodi": (env, p) => U.upucivanjaIzvodi(env, {
    ...adresa(p), samo_shodno: p.get("samo_shodno") === "1", cilj: p.get("cilj") ?? undefined, limit: broj(p.get("limit")),
  }),
  pojmovi: (env, p) => U.pojmovnik(env, { pojam: p.get("q") ?? p.get("pojam") ?? "", akt: p.get("akt") ?? undefined }),
  nalazi: (env, p) => {
    const izvor = p.get("izvor") as "lean" | "llm" | "heuristika" | "svi" | null;
    if (izvor && !["lean", "llm", "heuristika", "svi"].includes(izvor)) {
      throw new U.GreskaUpita("neispravan_unos", "izvor: lean | llm | heuristika | svi");
    }
    return U.kolizije(env, { ...adresa(p), status: p.get("status") ?? undefined, izvor: izvor ?? undefined });
  },
  formalno: (env, p) => U.proveriFormalno(env, adresa(p)),
};

const POCETNA = {
  naziv: "SerbianLaw MCP (pilot)",
  mcp: "/mcp (Streamable HTTP, zaglavlje Authorization: Bearer <ključ>)",
  api: Object.keys(RUTE).map((r) => `/api/v1/${r}`),
  izvor: "https://github.com/srmarjan-mdcs/SerbianLaw-public",
  napomena: U.NAPOMENA,
};

export default {
  async fetch(req: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    const url = new URL(req.url);
    const c = cors(req, env);

    if (url.pathname === "/" || url.pathname === "/zdravlje") {
      // Javno (bez ključa): sajt i korisnici vide ažurnost i bez prijave.
      return json({ ...POCETNA, stanje_baze: await U.stanje(env.KORPUS).catch(() => null) }, 200, c);
    }
    // Preflight ne nosi ključ, pa se odgovara pre provere pristupa (i za /mcp).
    if (req.method === "OPTIONS" && (url.pathname === "/mcp" || url.pathname.startsWith("/api/")))
      return new Response(null, { status: 204, headers: c });

    const jeMcp = url.pathname === "/mcp";
    const jeApi = url.pathname.startsWith("/api/v1/");
    if (!jeMcp && !jeApi) return json({ greska: "nije_pronadjeno" }, 404, c);

    const pristup = await proveriPristup(req, env);
    if (!pristup.ok) {
      const r = new Response(pristup.odgovor.body, pristup.odgovor);
      for (const [k, v] of Object.entries(c)) r.headers.set(k, v);
      return r;
    }

    if (jeMcp) {
      const handler = createMcpHandler(() => napraviServer(env), { route: "/mcp", corsOptions: false });
      const odg = await handler(req, env, ctx);
      if (Object.keys(c).length === 0) return odg;
      const r = new Response(odg.body, odg);
      for (const [k, v] of Object.entries(c)) r.headers.set(k, v);
      return r;
    }

    if (req.method !== "GET") return json({ greska: "metod_nije_dozvoljen" }, 405, c);
    const ruta = RUTE[url.pathname.slice("/api/v1/".length)];
    if (!ruta) return json({ greska: "nije_pronadjeno", rute: POCETNA.api }, 404, c);
    let st: U.Stanje | undefined;
    let z: Record<string, string> = c;
    try {
      st = await U.stanje(env.KORPUS);
      z = {
        ...c,
        "x-baza-azurirana": st.azurirano ?? "",
        "x-baza-glasnik": st.najnoviji_glasnik ?? "",
      };
      return json({ stanje_baze: st, ...(await ruta(env, url.searchParams) as object) }, 200, { ...z, "x-preostalo-danas": String(pristup.preostalo) });
    } catch (e) {
      if (e instanceof U.GreskaUpita) return json({ stanje_baze: st, greska: e.kod, poruka: e.message }, e.kod === "nije_pronadjeno" ? 404 : 400, z);
      console.error(JSON.stringify({ dogadjaj: "greska_api", ruta: url.pathname, greska: String((e as Error)?.message ?? e), stek: (e as Error)?.stack }));
      // sve prolazne greške D1 (preopterećenje, reset, istek vremena) posle iscrpljenih ponavljanja
      if (jeProlaznaGreska(e))
        return json({ greska: "privremeno_nedostupno", poruka: "Baza je trenutno preopterećena ili nedostupna; ponovite zahtev za nekoliko sekundi." }, 503, { ...z, "retry-after": "5" });
      return json({ greska: "interna_greska" }, 500, c);
    }
  },
} satisfies ExportedHandler<Env>;
