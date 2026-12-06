// Pages funkcija: javni pristup JSON API-ju bez izlaganja API ključa.
//
// Pregledač zove /api/v1/<ruta> na istom domenu kao sajt. Funkcija prosleđuje
// samo dozvoljene GET rute Worker-u serbianlaw-mcp preko service binding-a
// (interni poziv, ne ide preko javnog interneta), dodaje ključ sajta iz tajne
// SAJT_KLJUC i IP posetioca (x-sajt-ip), po kome Worker ograničava broj
// zahteva. Odgovori se keširaju na ivici, pa isti upiti ne troše kvotu.

interface Env {
  API?: Fetcher; // service binding na Worker serbianlaw-mcp (wrangler.toml)
  API_URL?: string; // samo lokalni razvoj (ima prednost nad binding-om), npr. http://localhost:8787
  SAJT_KLJUC?: string; // tajna: `wrangler pages secret put SAJT_KLJUC`
}

const DOZVOLJENE = new Set(["stanje", "akti", "pretraga", "odredba", "vazi", "istorija", "razlika", "upucivanja", "pojmovi", "nalazi"]);
// Samo parametri koje API čita (mcp/src/index.ts); ostali se odbacuju, pa
// nasumični parametri ne mogu da zaobiđu keš i troše kvotu.
const PARAMETRI = new Set(["q", "akt", "rezim", "limit", "id", "clan", "stav", "tacka", "datum", "od", "do", "smer", "status", "izvor"]);
const KES_SEKUNDI = 600;

function greska(status: number, kod: string, poruka: string): Response {
  return new Response(JSON.stringify({ greska: kod, poruka }), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
  });
}

export const onRequest: PagesFunction<Env> = async ({ request, env, params, waitUntil }) => {
  if (request.method !== "GET") return greska(405, "metod_nije_dozvoljen", "Dozvoljen je samo GET.");
  const ruta = Array.isArray(params.ruta) ? params.ruta.join("/") : String(params.ruta ?? "");
  if (!DOZVOLJENE.has(ruta)) return greska(404, "nije_pronadjeno", "Nepoznata ruta.");
  if (!env.SAJT_KLJUC || (!env.API && !env.API_URL)) return greska(503, "api_nije_podesen", "API sajta nije podešen.");

  const ulaz = new URL(request.url);
  // Kanonski upit (sortirani parametri) je ključ keša; kolačići i zaglavlja posetioca se ne prosleđuju.
  const vidjeni = new Set<string>();
  const p = new URLSearchParams(
    [...ulaz.searchParams]
      .filter(([k]) => PARAMETRI.has(k) && !vidjeni.has(k) && vidjeni.add(k))
      .map(([k, v]) => [k, v.slice(0, 500)] as [string, string])
      .sort(([a], [b]) => a.localeCompare(b)),
  );
  const kanonski = new URL(`${ulaz.origin}/api/v1/${ruta}?${p}`);
  const kes = (caches as unknown as { default: Cache }).default;
  const izKesa = await kes.match(kanonski.toString());
  if (izKesa) return izKesa;

  const cilj = new URL(`/api/v1/${ruta}?${p}`, env.API_URL ?? "https://serbianlaw-mcp.internal");
  const zahtev = new Request(cilj.toString(), {
    headers: {
      authorization: `Bearer ${env.SAJT_KLJUC}`,
      accept: "application/json",
      "x-sajt-ip": request.headers.get("cf-connecting-ip") ?? "nepoznato",
    },
  });
  let odg: Response;
  try {
    odg = env.API_URL || !env.API ? await fetch(zahtev) : await env.API.fetch(zahtev);
  } catch {
    return greska(502, "api_nedostupan", "API trenutno nije dostupan.");
  }

  const zaglavlja = new Headers({ "content-type": odg.headers.get("content-type") ?? "application/json; charset=utf-8" });
  for (const h of ["x-baza-azurirana", "x-baza-glasnik", "retry-after"]) {
    const v = odg.headers.get(h);
    if (v) zaglavlja.set(h, v);
  }
  zaglavlja.set("cache-control", odg.ok ? `public, max-age=${KES_SEKUNDI}` : "no-store");
  const izlaz = new Response(odg.body, { status: odg.status, headers: zaglavlja });
  if (odg.ok) waitUntil(kes.put(kanonski.toString(), izlaz.clone()));
  return izlaz;
};
