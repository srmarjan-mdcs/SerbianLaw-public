import { NAPOMENA } from "./upiti";

// Odgovori alata idu u kontekst modela pri svakom sledećem potezu, pa su
// sažeti: bez ponovljene napomene, sa kratkim citatom (puni citat daje JSON API).
type Json = unknown;
const SUVISNO = new Set(["tekst_hash", "skor", "pronadjeno_preko", "vektorski_indeks"]);

function jeCitat(x: Record<string, unknown>): boolean {
  return typeof x.oznaka === "string" && "repo_url" in x;
}
export function sazmi(x: Json, izostavi: ReadonlySet<string> = new Set()): Json {
  if (Array.isArray(x)) return x.map((y) => sazmi(y, izostavi));
  if (!x || typeof x !== "object") return x;
  const o = x as Record<string, unknown>;
  if (jeCitat(o)) return { id: o.id, akt: o.akt, oznaka: o.oznaka, glasnik: o.glasnik, eli: o.eli ?? undefined, url: o.pis_url ?? o.izvor_url };
  const out: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(o)) {
    if (v === undefined || izostavi.has(k) || SUVISNO.has(k)) continue;
    if (k === "napomena" && v === NAPOMENA) continue;
    out[k] = sazmi(v, izostavi);
  }
  return out;
}
