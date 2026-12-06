// Prijava API ključem, kratkoročni rate limit i dnevne kvote.
//
// Zahtevi Workera dele se sa ostalim Workerima na nalogu (whyat), pa server
// ima i globalni dnevni plafon (GLOBALNI_DNEVNI_LIMIT) da ne potroši
// zajedničku mesečnu kvotu Workers Paid plana.
//
// Bez ključa server je javan: limit po IP-u (RL_IP) i poseban dnevni plafon za
// sve anonimne zajedno (ANONIMNI_DNEVNI_LIMIT), manji od globalnog, tako da
// anonimni saobraćaj ne može da potroši kvotu sajta i ličnih ključeva.

export interface PristupEnv {
  PRISTUP: D1Database;
  RL_KLJUC?: RateLimit;
  RL_IP?: RateLimit;
  /** Limit po posetiocu sajta (ključ sajta + IP iz x-sajt-ip). */
  RL_SAJT?: RateLimit;
  GLOBALNI_DNEVNI_LIMIT?: string;
  /** Dnevni plafon za sve zahteve bez ključa zajedno; "0" isključuje anonimni pristup. */
  ANONIMNI_DNEVNI_LIMIT?: string;
  /** id ključa kojim Pages funkcija sajta zove API (podrazumevano "sajt"). */
  SAJT_KLJUC_ID?: string;
}

export interface Kljuc {
  id: string;
  opis: string | null;
  dnevni_limit: number;
}

export type RezultatPristupa = { ok: true; kljuc: Kljuc; preostalo: number } | { ok: false; odgovor: Response };

export async function sha256Hex(tekst: string): Promise<string> {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(tekst));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function greska(status: number, kod: string, poruka: string, zaglavlja: Record<string, string> = {}): Response {
  return new Response(JSON.stringify({ greska: kod, poruka }), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", ...zaglavlja },
  });
}

export function izvuciKljuc(req: Request): string | null {
  const auth = req.headers.get("authorization");
  if (auth?.toLowerCase().startsWith("bearer ")) return auth.slice(7).trim() || null;
  return req.headers.get("x-api-key")?.trim() || null;
}

export async function proveriPristup(req: Request, env: PristupEnv): Promise<RezultatPristupa> {
  const ip = req.headers.get("cf-connecting-ip") ?? "lokalno";
  const token = izvuciKljuc(req);
  if (!token) {
    const anonimni = Number(env.ANONIMNI_DNEVNI_LIMIT ?? "10000");
    if (env.RL_IP && !(await env.RL_IP.limit({ key: ip })).success) {
      return { ok: false, odgovor: greska(429, "previse_zahteva", "Previše zahteva bez ključa u minuti; pokušajte ponovo za minut ili koristite lični ključ.", { "retry-after": "60" }) };
    }
    if (!(anonimni > 0)) {
      return {
        ok: false,
        odgovor: greska(401, "potreban_kljuc", "Potreban je API ključ: zaglavlje `Authorization: Bearer <ključ>` ili `X-Api-Key`.", {
          "www-authenticate": 'Bearer realm="serbianlaw"',
        }),
      };
    }
    // Kad je anonimna kvota za današnji UTC dan potrošena, odbij bez upisa u D1
    // (keš po izolatu; posle ponoći UTC dan se menja i keš više ne važi).
    if (anonimnaKvotaPotrosenaDana === new Date().toISOString().slice(0, 10)) {
      return { ok: false, odgovor: greska(429, "dnevna_kvota", PORUKA_ANONIMNI, { "retry-after": "3600" }) };
    }
    const r = await dnevnaKvota(env, { id: ANONIMNI_ID, opis: "pristup bez ključa", dnevni_limit: anonimni },
      PORUKA_ANONIMNI);
    if (!r.ok && r.odgovor.status === 429) anonimnaKvotaPotrosenaDana = new Date().toISOString().slice(0, 10);
    return r;
  }
  const kljuc = await env.PRISTUP
    .prepare("SELECT id, opis, dnevni_limit FROM kljucevi WHERE hash = ? AND aktivan = 1")
    .bind(await sha256Hex(token))
    .first<Kljuc>();
  if (!kljuc) {
    if (env.RL_IP && !(await env.RL_IP.limit({ key: ip })).success) {
      return { ok: false, odgovor: greska(429, "previse_zahteva", "Previše neuspešnih pokušaja.", { "retry-after": "60" }) };
    }
    return { ok: false, odgovor: greska(401, "neispravan_kljuc", "API ključ nije ispravan ili je opozvan.") };
  }
  // Ključ sajta dele svi posetioci, pa se kratkoročni limit računa po posetiocu
  // (IP koji prosleđuje Pages funkcija). Zaglavlju se veruje samo uz ključ sajta,
  // koji je tajna na Cloudflare-u i nikad ne ide u pregledač.
  const jeSajt = kljuc.id === (env.SAJT_KLJUC_ID ?? "sajt");
  const limiter = jeSajt ? env.RL_SAJT ?? env.RL_IP : env.RL_KLJUC;
  const rlKljuc = jeSajt ? `sajt:${req.headers.get("x-sajt-ip") ?? ip}` : kljuc.id;
  if (limiter && !(await limiter.limit({ key: rlKljuc })).success) {
    const poruka = jeSajt ? "Previše zahteva u minuti; pokušajte ponovo za minut." : "Prekoračen broj zahteva u minuti za ovaj ključ.";
    return { ok: false, odgovor: greska(429, "previse_zahteva", poruka, { "retry-after": "60" }) };
  }
  return dnevnaKvota(env, kljuc, `Dnevna kvota ključa (${kljuc.dnevni_limit}) je potrošena.`);
}

const PORUKA_ANONIMNI = "Dnevna kvota za pristup bez ključa je potrošena; pokušajte sutra (UTC) ili koristite lični ključ.";
/** UTC dan za koji je ovaj izolat video potrošenu anonimnu kvotu (izbegava D1 upise za odbijene). */
let anonimnaKvotaPotrosenaDana = "";

/** id pod kojim se broje svi zahtevi bez ključa (nije pravi ključ u bazi). */
export const ANONIMNI_ID = "~anonimni";

async function dnevnaKvota(env: PristupEnv, kljuc: Kljuc, porukaKvote: string): Promise<RezultatPristupa> {
  const dan = new Date().toISOString().slice(0, 10);
  const upis = env.PRISTUP.prepare(
    "INSERT INTO potrosnja (dan, kljuc_id, broj) VALUES (?1, ?2, 1) " +
      "ON CONFLICT (dan, kljuc_id) DO UPDATE SET broj = broj + 1 RETURNING broj",
  );
  // Prvo kvota ključa (ili svih anonimnih): zahtevi odbijeni zbog nje ne troše
  // globalni plafon, pa jedan ključ ne može da obori server ostalima.
  const brojKljuc = (await upis.bind(dan, kljuc.id).first<{ broj: number }>())?.broj ?? 0;
  if (brojKljuc > kljuc.dnevni_limit) {
    return { ok: false, odgovor: greska(429, "dnevna_kvota", porukaKvote, { "retry-after": "3600" }) };
  }
  const brojUkupno = (await upis.bind(dan, "*").first<{ broj: number }>())?.broj ?? 0;
  const globalni = Number(env.GLOBALNI_DNEVNI_LIMIT ?? "20000");
  if (brojUkupno > globalni) {
    return { ok: false, odgovor: greska(503, "dnevni_budzet_potrosen", "Dnevni budžet zahteva servera je potrošen; pokušajte sutra (UTC).", { "retry-after": "3600" }) };
  }
  return { ok: true, kljuc, preostalo: kljuc.dnevni_limit - brojKljuc };
}
