// Semantička pretraga bez Vectorize-a, tri koraka:
//   1. u memoriji izolata: PCA projekcija na proj_bitova bitova (32 B po stavu), Hamming → KANDIDATA1
//   2. pun binarni vektor (128 B) tih kandidata iz D1, Hamming → KANDIDATA
//   3. int8 preračunavanje iz D1 → top k
// Format bez projekcije (proj_bitova = 0): u memoriji je pun binarni vektor, korak 2 se preskače.
// Format pravi skripte/vektori_lokalno.py (vidi skripte/vektori_zajednicko.py).

import { sPonavljanjem } from "./d1";

export const DIM = 1024;
const RECI = DIM / 32;               // uint32 reči po punom binarnom vektoru
export const KANDIDATA = 300;
export const KANDIDATA1 = 2000;      // iz projekcije (skripte/oceni_projekciju.py)
export const FORMAT = "3";           // verzija formata tabela (skripte/vektori_lokalno.py)
const PROVERA_MS = 5 * 60_000;       // koliko često se proverava da li je indeks u bazi promenjen
const PROVERA_PRAZNO_MS = 15_000;   // kad vektora nema u bazi
// 32 bloka (~260 KB) po upitu: ceo indeks (660 hiljada vektora, ~21 MB) je ~80 kratkih upita
// umesto ~26 dugih, pa upiti drugih izolata ne čekaju predugo iza njih u redu D1.
const BLOKOVA_PO_UPITU = 32;

export interface VektorskiIndeks {
  izgradjeno: string;
  model: string | null;
  broj: number;
  reci: number;          // uint32 reči po vektoru u memoriji (RECI ili proj_bitova / 32)
  bitovi: Uint32Array;   // broj × reci
  /** PCA projekcija (null: u memoriji je pun binarni vektor). */
  proj: { mu: Float32Array; w: Float32Array } | null;
  akti: Uint16Array;     // indeks akta po vektoru
  aktiImena: string[];
}

function uBajtove(x: unknown): Uint8Array {
  if (x instanceof Uint8Array) return x;
  if (x instanceof ArrayBuffer) return new Uint8Array(x);
  if (ArrayBuffer.isView(x)) return new Uint8Array(x.buffer, x.byteOffset, x.byteLength);
  if (Array.isArray(x)) return Uint8Array.from(x as number[]);
  throw new Error("neočekivan BLOB iz D1");
}

// ------------------------------------------------------------------ učitavanje i keš po izolatu

const kes = new WeakMap<D1Database, { proveraDo: number; izgradjeno: string | null; indeks: Promise<VektorskiIndeks | null> }>();

/** Vrednost koju je vektori_lokalno.py podelio na kljuc.0, kljuc.1, … (naredba u D1 je najviše 100 KB). */
export function spojiMeta(meta: Record<string, string>, kljuc: string): string {
  const n = Number(meta[`${kljuc}_delova`] ?? 0);
  if (!n) return meta[kljuc];
  let s = "";
  for (let i = 0; i < n; i++) {
    const d = meta[`${kljuc}.${i}`];
    if (d === undefined) throw new Error(`vektori_meta: nedostaje ${kljuc}.${i}`);
    s += d;
  }
  return s;
}

async function procitajMeta(db: D1Database): Promise<Record<string, string> | null> {
  try {
    const r = await sPonavljanjem(() => db.prepare("SELECT kljuc, vrednost FROM vektori_meta").all<{ kljuc: string; vrednost: string }>());
    return Object.fromEntries(r.results.map((x) => [x.kljuc, x.vrednost]));
  } catch (e) {
    if (String(e).includes("no such table")) return null;
    throw e;
  }
}

/** Otisak izdanja korpusa iz kojeg su vektori (vektori_meta.otisak_korpusa), null ako ga nema. */
export async function otisakVektora(db: D1Database): Promise<string | null> {
  try {
    const r = await sPonavljanjem(() => db.prepare("SELECT vrednost FROM vektori_meta WHERE kljuc = 'otisak_korpusa'")
      .first<{ vrednost: string }>());
    return r?.vrednost ?? null;
  } catch (e) {
    if (String(e).includes("no such table")) return null;
    throw e;
  }
}

async function ucitaj(db: D1Database, meta: Record<string, string>): Promise<VektorskiIndeks> {
  if (meta.format !== FORMAT)
    throw new Error(`vektori u bazi su formata ${meta.format ?? "1"}, a Worker očekuje ${FORMAT}; ponovo pokrenuti skripte/vektori_lokalno.py`);
  const broj = Number(meta.broj);
  if (Number(meta.dim) !== DIM) throw new Error(`vektori imaju ${meta.dim} dimenzija, očekivano ${DIM}`);
  const projBitova = Number(meta.proj_bitova ?? 0);
  const reci = projBitova ? projBitova / 32 : RECI;
  let proj: VektorskiIndeks["proj"] = null;
  if (projBitova) {
    const r = (await sPonavljanjem(() => db.prepare("SELECT red, w FROM vektori_projekcija ORDER BY red").all<{ red: number; w: unknown }>())).results;
    const mu = new Float32Array(DIM);
    const w = new Float32Array(projBitova * DIM);
    for (const x of r) {
      const b = uBajtove(x.w);
      const f = new Float32Array(b.slice().buffer); // float32 LE
      if (x.red < 0) mu.set(f); else w.set(f, x.red * DIM);
    }
    if (r.length !== projBitova + 1) throw new Error(`vektori_projekcija ima ${r.length} redova, očekivano ${projBitova + 1}`);
    proj = { mu, w };
  }
  const bitovi = new Uint32Array(broj * reci);
  const bajtovi = new Uint8Array(bitovi.buffer);
  const akti = new Uint16Array(broj);
  const aktiBajtovi = new Uint8Array(akti.buffer);
  for (let od = 0; ; od += BLOKOVA_PO_UPITU) {
    const r = await sPonavljanjem(() => db
      .prepare("SELECT od_ord, broj, bitovi, akti FROM vektori_blokovi WHERE blok >= ?1 AND blok < ?2 ORDER BY blok")
      .bind(od, od + BLOKOVA_PO_UPITU)
      .all<{ od_ord: number; broj: number; bitovi: unknown; akti: unknown }>());
    if (r.results.length === 0) break;
    for (const b of r.results) {
      bajtovi.set(uBajtove(b.bitovi), b.od_ord * reci * 4);
      aktiBajtovi.set(uBajtove(b.akti), b.od_ord * 2); // uint16, little-endian
    }
  }
  return { izgradjeno: meta.izgradjeno, model: meta.workers_ai_model ?? null, broj, reci, bitovi, proj, akti, aktiImena: JSON.parse(spojiMeta(meta, "akti")) };
}

/** Indeks iz D1 (null ako vektori nisu učitani u bazu). Ponovo se čita samo kad se promeni u bazi. */
export function vektorskiIndeks(db: D1Database): Promise<VektorskiIndeks | null> {
  const sada = Date.now();
  const s = kes.get(db);
  if (s && s.proveraDo > sada) return s.indeks;
  const indeks = (async () => {
    const meta = await procitajMeta(db);
    if (!meta) {
      // npr. dok vektori.sql puni tabele: zadrži poslednji važeći indeks
      const stari = s ? await s.indeks.catch(() => null) : null;
      return stari;
    }
    if (s && s.izgradjeno === meta.izgradjeno) {
      const stari = await s.indeks.catch(() => null);
      if (stari) return stari;
    }
    const t0 = Date.now();
    const ix = await ucitaj(db, meta);
    console.log(JSON.stringify({ dogadjaj: "vektorski_indeks_ucitan", vektora: ix.broj, ms: Date.now() - t0 }));
    return ix;
  })();
  const zapis = { proveraDo: sada + PROVERA_MS, izgradjeno: null as string | null, indeks };
  indeks.then(
    (i) => {
      zapis.izgradjeno = i?.izgradjeno ?? null;
      if (!i) zapis.proveraDo = Date.now() + PROVERA_PRAZNO_MS; // vektori još nisu u bazi: proveri uskoro
    },
    () => { if (kes.get(db) === zapis) kes.delete(db); },
  );
  kes.set(db, zapis);
  return indeks;
}

// ------------------------------------------------------------------ pretraga

function popcount(x: number): number {
  x = x - ((x >>> 1) & 0x55555555);
  x = (x & 0x33333333) + ((x >>> 2) & 0x33333333);
  return (((x + (x >>> 4)) & 0x0f0f0f0f) * 0x01010101) >>> 24;
}

export function uBinarno(v: ArrayLike<number>): Uint32Array {
  const out = new Uint32Array(RECI);
  const b = new Uint8Array(out.buffer);
  for (let i = 0; i < DIM; i++) if (v[i] > 0) b[i >> 3] |= 1 << (i & 7);
  return out;
}

/** Bitovi PCA projekcije upita: bit i = 1 ako je (v - mu) · w_i > 0 (kao binarno_proj u Pythonu). */
export function uBinarnoProj(v: ArrayLike<number>, mu: Float32Array, w: Float32Array): Uint32Array {
  const bitova = w.length / DIM;
  const out = new Uint32Array(bitova / 32);
  const b = new Uint8Array(out.buffer);
  const c = new Float64Array(DIM);
  for (let j = 0; j < DIM; j++) c[j] = v[j] - mu[j];
  for (let i = 0; i < bitova; i++) {
    let s = 0;
    for (let j = 0, o = i * DIM; j < DIM; j++) s += c[j] * w[o + j];
    if (s > 0) b[i >> 3] |= 1 << (i & 7);
  }
  return out;
}

function hammingRec(a: Uint32Array, o: number, q: Uint32Array): number {
  let d = 0;
  for (let w = 0; w < q.length; w++) d += popcount(a[o + w] ^ q[w]);
  return d;
}

/** `n` najmanjih po rastojanju `rast` (rastojanja > max se ne biraju), bez sortiranja svih. */
function najblizi(rast: Uint16Array, max: number, n: number): number[] {
  const hist = new Uint32Array(max + 2);
  for (let i = 0; i < rast.length; i++) if (rast[i] <= max) hist[rast[i]]++;
  // prag: najmanje rastojanje do kog ima bar n kandidata
  let prag = 0;
  for (let zbir = 0; prag <= max; prag++) { zbir += hist[prag]; if (zbir >= n) break; }
  if (prag > max) prag = max;
  // dva prolaza: svi strogo bliži od praga, pa na samom pragu do n
  const out: number[] = [];
  for (let i = 0; i < rast.length; i++) if (rast[i] < prag) out.push(i);
  for (let i = 0; i < rast.length && out.length < n; i++) if (rast[i] === prag) out.push(i);
  out.sort((a, b) => rast[a] - rast[b]);
  return out;
}

/** Redni brojevi `n` vektora najbližih upitu po Hamming rastojanju nad indeksom u memoriji
 *  (projekcija ili pun binarni vektor; opciono samo za jedan akt). */
export function hammingKandidati(ix: VektorskiIndeks, upit: ArrayLike<number>, n: number, akt?: number): number[] {
  const q = ix.proj ? uBinarnoProj(upit, ix.proj.mu, ix.proj.w) : uBinarno(upit);
  const max = ix.reci * 32;
  const rast = new Uint16Array(ix.broj);
  for (let i = 0, o = 0; i < ix.broj; i++, o += ix.reci) {
    // vektori drugih akata dobijaju rastojanje max + 1 i nikad ne ulaze
    rast[i] = akt !== undefined && ix.akti[i] !== akt ? max + 1 : hammingRec(ix.bitovi, o, q);
  }
  return najblizi(rast, max, n);
}

/** Drugi korak (samo uz projekciju): pun binarni vektor kandidata iz D1 → `n` najbližih. */
async function suziPunimBinarnim(db: D1Database, upit: ArrayLike<number>, kand: number[], n: number): Promise<number[]> {
  if (kand.length <= n) return kand;
  const q = uBinarno(upit);
  const r = (await sPonavljanjem(() => db
    .prepare("SELECT ord, bitovi FROM vektori WHERE ord IN (SELECT value FROM json_each(?1))")
    .bind(JSON.stringify(kand))
    .all<{ ord: number; bitovi: unknown }>())).results;
  const ord = r.map((x) => x.ord);
  const rast = Uint16Array.from(r, (x) => {
    const b = uBajtove(x.bitovi);
    return hammingRec(new Uint32Array(b.slice().buffer), 0, q);
  });
  return najblizi(rast, DIM, n).map((i) => ord[i]);
}

/** Pun postupak: Hamming kandidati (uz projekciju u dva koraka), pa int8 preračunavanje iz D1. Vraća ID-jeve odredbi. */
export async function pretraziVektore(db: D1Database, ix: VektorskiIndeks, upit: ArrayLike<number>, k: number, aktId?: string): Promise<{ id: string; skor: number }[]> {
  let akt: number | undefined;
  if (aktId !== undefined) {
    akt = ix.aktiImena.indexOf(aktId);
    if (akt < 0) return [];
  }
  const n = Math.max(KANDIDATA, k * 10);
  let kand = hammingKandidati(ix, upit, ix.proj ? Math.max(KANDIDATA1, n) : n, akt);
  if (ix.proj) kand = await suziPunimBinarnim(db, upit, kand, n);
  if (kand.length === 0) return [];
  const redovi = (await sPonavljanjem(() => db
    .prepare("SELECT ord, odredba_id, skala, int8 FROM vektori WHERE ord IN (SELECT value FROM json_each(?1))")
    .bind(JSON.stringify(kand))
    .all<{ ord: number; odredba_id: string; skala: number; int8: unknown }>())).results;
  return redovi
    .map((r) => {
      const b = uBajtove(r.int8);
      const q8 = new Int8Array(b.buffer, b.byteOffset, b.byteLength);
      let s = 0;
      for (let i = 0; i < DIM; i++) s += q8[i] * upit[i];
      return { id: r.odredba_id, skor: s * r.skala };
    })
    .sort((a, b) => b.skor - a.skor)
    .slice(0, k);
}

// ------------------------------------------------------------------ vektor upita

/** Test vektor bez modela; isti kao lazni_vektor u skripte/vektori_zajednicko.py. */
export function lazniVektor(tekst: string): Float32Array {
  let h = 0x811c9dc5;
  for (const b of new TextEncoder().encode(tekst)) { h ^= b; h = Math.imul(h, 0x01000193) >>> 0; }
  let x = h || 1;
  const v = new Float64Array(DIM);
  let norma = 0;
  for (let i = 0; i < DIM; i++) {
    x = (x ^ (x << 13)) >>> 0;
    x = (x ^ (x >>> 17)) >>> 0;
    x = (x ^ (x << 5)) >>> 0;
    v[i] = (x / 4294967296) * 2 - 1;
    norma += v[i] * v[i];
  }
  norma = Math.sqrt(norma);
  return Float32Array.from(v, (a) => a / norma);
}

export function normalizujVektor(v: ArrayLike<number>): Float32Array {
  let n = 0;
  for (let i = 0; i < v.length; i++) n += v[i] * v[i];
  n = Math.sqrt(n) || 1;
  return Float32Array.from(v as ArrayLike<number>, (a) => a / n);
}
