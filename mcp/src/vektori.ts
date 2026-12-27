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
/** Iz projekcije. Sa 2.000 se nad 1,7 miliona stavova od tačnih prvih 10 zadrži 94,5%, sa 5.000 96,9%
 *  (skripte/oceni_siroko.py). */
export const KANDIDATA1 = 5000;
/** Verzije formata tabela (skripte/vektori_lokalno.py) koje Worker čita. U formatu 3 je vektori.ord mesto
 *  u indeksu, a od formata 4 je stabilan po aktu (akti_baze). Format 3 ostaje da nov Worker radi i pre
 *  prve objave korpusa u formatu 4. */
export const FORMATI: readonly string[] = ["3", "4"];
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
  /** Početak opsega vektori.ord po aktu (null: format 3, ord je mesto u indeksu). */
  aktiBaze: number[] | null;
  /** Odakle je učitan: jedan objekat iz R2 ili blokovi iz D1 (rezerva). */
  izvor: "r2" | "d1";
}

// ------------------------------------------------------------------ indeks iz R2

const R2_MAGIJA = "SLVI";
const R2_VERZIJA = 1;

/** Čita fajl koji pravi r2_indeks u skripte/vektori_zajednicko.py. Delovi su poravnati na 8 B,
 *  pa su nizovi pogledi na isti bafer (bez kopiranja). */
export function citajR2Indeks(buf: ArrayBuffer, meta: Record<string, string>): VektorskiIndeks {
  if (buf.byteLength < 12) throw new Error(`R2 indeks: fajl ima samo ${buf.byteLength} B`);
  const dv = new DataView(buf);
  const magija = new TextDecoder().decode(new Uint8Array(buf, 0, 4));
  if (magija !== R2_MAGIJA) throw new Error("R2 indeks: pogrešan početak fajla");
  if (dv.getUint32(4, true) !== R2_VERZIJA) throw new Error(`R2 indeks: verzija ${dv.getUint32(4, true)}, očekivano ${R2_VERZIJA}`);
  const duzinaZaglavlja = dv.getUint32(8, true);
  if (12 + duzinaZaglavlja > buf.byteLength) throw new Error(`R2 indeks: zaglavlje (${duzinaZaglavlja} B) je duže od fajla (${buf.byteLength} B)`);
  const z = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 12, duzinaZaglavlja))) as {
    format: string; izgradjeno: string; broj: number; dim: number; proj_bitova: number;
    delovi: Record<string, [number, number]>;
  };
  // objekat mora biti isto izdanje kao vektori_meta (i tabela vektori za int8) u D1
  if (z.izgradjeno !== meta.izgradjeno || z.broj !== Number(meta.broj) || z.format !== meta.format)
    throw new Error(`R2 indeks (${z.izgradjeno}, ${z.broj}) nije izdanje iz D1 (${meta.izgradjeno}, ${meta.broj})`);
  if (z.dim !== DIM) throw new Error(`R2 indeks ima ${z.dim} dimenzija, očekivano ${DIM}`);
  const reci = z.proj_bitova ? z.proj_bitova / 32 : RECI;
  const deo = (ime: string, bajtova: number): [number, number] => {
    const d = z.delovi[ime];
    if (!d || d[1] !== bajtova || d[0] % 8 || d[0] + d[1] > buf.byteLength) throw new Error(`R2 indeks: neispravan deo ${ime}`);
    return d;
  };
  const [ob, lb] = deo("bitovi", z.broj * reci * 4);
  const [oa] = deo("akti", z.broj * 2);
  let proj: VektorskiIndeks["proj"] = null;
  if (z.proj_bitova) {
    const [om] = deo("mu", DIM * 4);
    const [ow] = deo("w", z.proj_bitova * DIM * 4);
    proj = { mu: new Float32Array(buf, om, DIM), w: new Float32Array(buf, ow, z.proj_bitova * DIM) };
  }
  const aktiImena: string[] = JSON.parse(spojiMeta(meta, "akti"));
  return {
    izgradjeno: z.izgradjeno, model: meta.workers_ai_model ?? null, broj: z.broj, reci,
    bitovi: new Uint32Array(buf, ob, lb / 4), proj, akti: new Uint16Array(buf, oa, z.broj),
    aktiImena, aktiBaze: citajBaze(meta, aktiImena.length), izvor: "r2",
  };
}

async function ucitajIzR2(r2: R2Bucket, meta: Record<string, string>): Promise<VektorskiIndeks | null> {
  // jedno ponavljanje posle kratke pauze: prolazna greška R2 bi inače odmah značila spor
  // put kroz D1 (~80 upita); oštećen objekat (citajR2Indeks) se ne ponavlja
  let buf: ArrayBuffer | null = null;
  for (let pokusaj = 1; ; pokusaj++) {
    try {
      const obj = await r2.get(meta.r2_kljuc);
      if (!obj) return null;
      buf = await obj.arrayBuffer();
      break;
    } catch (e) {
      if (pokusaj >= 2) throw e;
      console.warn(JSON.stringify({ dogadjaj: "r2_ponavljanje", kljuc: meta.r2_kljuc, greska: String((e as Error)?.message ?? e) }));
      await new Promise((r) => setTimeout(r, 200));
    }
  }
  return citajR2Indeks(buf, meta);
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

/** Početak opsega vektori.ord po aktu; mora ih biti tačno koliko i akata, inače bi ordoviMesta dao NaN. */
export function citajBaze(meta: Record<string, string>, akata: number): number[] | null {
  if (meta.format === "3") return null;
  const baze = JSON.parse(spojiMeta(meta, "akti_baze") ?? "null") as number[] | null;
  if (!Array.isArray(baze) || baze.length !== akata || !baze.every(Number.isSafeInteger))
    throw new Error("vektori_meta: neispravne akti_baze");
  return baze;
}

/** vektori.ord za mesta u indeksu: početak opsega akta + redni broj stava u aktu. Stavovi jednog akta su u
 *  indeksu jedan za drugim, pa je prvi stav akta tamo gde se akt prvi put javlja. */
export function ordoviMesta(ix: Pick<VektorskiIndeks, "akti" | "aktiBaze">, mesta: number[]): number[] {
  const baze = ix.aktiBaze;
  if (!baze) return mesta;
  let prvi = prviStavovi.get(ix.akti);
  if (!prvi) {
    prvi = new Uint32Array(baze.length);
    for (let i = ix.akti.length - 1; i >= 0; i--) prvi[ix.akti[i]] = i;
    prviStavovi.set(ix.akti, prvi);
  }
  return mesta.map((m) => baze[ix.akti[m]] + m - prvi[ix.akti[m]]);
}
const prviStavovi = new WeakMap<Uint16Array, Uint32Array>();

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
  if (!FORMATI.includes(meta.format))
    throw new Error(`vektori u bazi su formata ${meta.format ?? "1"}, a Worker čita ${FORMATI.join(", ")}; ponovo pokrenuti skripte/vektori_lokalno.py`);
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
  const aktiImena: string[] = JSON.parse(spojiMeta(meta, "akti"));
  return { izgradjeno: meta.izgradjeno, model: meta.workers_ai_model ?? null, broj, reci, bitovi, proj, akti, aktiImena, aktiBaze: citajBaze(meta, aktiImena.length), izvor: "d1" };
}

/** Indeks za pretragu (null ako vektori nisu učitani u bazu). Izdanje određuje vektori_meta u D1;
 *  sam indeks (~23 MB) se čita iz R2 ako je objekat tu, inače iz blokova u D1. Ponovo se čita samo
 *  kad se izdanje u bazi promeni. */
export function vektorskiIndeks(db: D1Database, r2?: R2Bucket): Promise<VektorskiIndeks | null> {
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
    if (!FORMATI.includes(meta.format))
      throw new Error(`vektori u bazi su formata ${meta.format ?? "1"}, a Worker čita ${FORMATI.join(", ")}; ponovo pokrenuti skripte/vektori_lokalno.py`);
    const t0 = Date.now();
    let ix: VektorskiIndeks | null = null;
    if (r2 && meta.r2_kljuc) {
      try {
        ix = await ucitajIzR2(r2, meta);
        if (!ix) console.warn(JSON.stringify({ dogadjaj: "r2_indeks_nema", kljuc: meta.r2_kljuc }));
      } catch (e) {
        console.error(JSON.stringify({ dogadjaj: "r2_indeks_greska", kljuc: meta.r2_kljuc, greska: String((e as Error)?.message ?? e) }));
      }
    }
    ix ??= await ucitaj(db, meta);
    console.log(JSON.stringify({ dogadjaj: "vektorski_indeks_ucitan", izvor: ix.izvor, vektora: ix.broj, ms: Date.now() - t0 }));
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

/** Pun postupak: Hamming kandidati (uz projekciju u dva koraka), pa int8 preračunavanje iz D1. Vraća ID-jeve odredbi.
 *  `dodatak` se sabira sa kosinusom svih KANDIDATA (npr. prednost zakona), pre sečenja na k. */
export async function pretraziVektore(db: D1Database, ix: VektorskiIndeks, upit: ArrayLike<number>, k: number, aktId?: string, dodatak?: (aktId: string) => number): Promise<{ id: string; skor: number }[]> {
  let akt: number | undefined;
  if (aktId !== undefined) {
    akt = ix.aktiImena.indexOf(aktId);
    if (akt < 0) return [];
  }
  const n = Math.max(KANDIDATA, k * 10);
  let kand = hammingKandidati(ix, upit, ix.proj ? Math.max(KANDIDATA1, n) : n, akt);
  kand = ordoviMesta(ix, kand); // od ovde su vektori.ord, ne mesta u indeksu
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
      return { id: r.odredba_id, skor: s * r.skala + (dodatak?.(r.odredba_id.split("/", 1)[0]) ?? 0) };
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
