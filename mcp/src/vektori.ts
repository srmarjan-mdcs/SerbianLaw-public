// Semantička pretraga bez Vectorize-a: binarni vektori (128 B) u memoriji
// izolata za brzu Hamming pretragu, pa int8 preračunavanje kandidata iz D1.
// Format pravi skripte/vektori_lokalno.py (vidi skripte/vektori_zajednicko.py).

export const DIM = 1024;
const RECI = DIM / 32;               // uint32 reči po binarnom vektoru
export const KANDIDATA = 300;
export const FORMAT = "2";           // verzija formata tabela (skripte/vektori_lokalno.py)
const PROVERA_MS = 5 * 60_000;       // koliko često se proverava da li je indeks u bazi promenjen
const PROVERA_PRAZNO_MS = 15_000;   // kad vektora nema u bazi
const BLOKOVA_PO_UPITU = 100;

export interface VektorskiIndeks {
  izgradjeno: string;
  model: string | null;
  broj: number;
  bitovi: Uint32Array;   // broj × RECI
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

async function procitajMeta(db: D1Database): Promise<Record<string, string> | null> {
  try {
    const r = await db.prepare("SELECT kljuc, vrednost FROM vektori_meta").all<{ kljuc: string; vrednost: string }>();
    return Object.fromEntries(r.results.map((x) => [x.kljuc, x.vrednost]));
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
  const bitovi = new Uint32Array(broj * RECI);
  const bajtovi = new Uint8Array(bitovi.buffer);
  const akti = new Uint16Array(broj);
  const aktiBajtovi = new Uint8Array(akti.buffer);
  for (let od = 0; ; od += BLOKOVA_PO_UPITU) {
    const r = await db
      .prepare("SELECT od_ord, broj, bitovi, akti FROM vektori_blokovi WHERE blok >= ?1 AND blok < ?2 ORDER BY blok")
      .bind(od, od + BLOKOVA_PO_UPITU)
      .all<{ od_ord: number; broj: number; bitovi: unknown; akti: unknown }>();
    if (r.results.length === 0) break;
    for (const b of r.results) {
      bajtovi.set(uBajtove(b.bitovi), b.od_ord * (DIM / 8));
      aktiBajtovi.set(uBajtove(b.akti), b.od_ord * 2); // uint16, little-endian
    }
  }
  return { izgradjeno: meta.izgradjeno, model: meta.workers_ai_model ?? null, broj, bitovi, akti, aktiImena: JSON.parse(meta.akti) };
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
    return ucitaj(db, meta);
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

/** Redni brojevi `n` vektora najbližih upitu po Hamming rastojanju (opciono samo za jedan akt). */
export function hammingKandidati(ix: VektorskiIndeks, upit: ArrayLike<number>, n: number, akt?: number): number[] {
  const q = uBinarno(upit);
  const rast = new Uint16Array(ix.broj);
  const hist = new Uint32Array(DIM + 2);
  for (let i = 0, o = 0; i < ix.broj; i++, o += RECI) {
    if (akt !== undefined && ix.akti[i] !== akt) { rast[i] = DIM + 1; continue; }
    let d = 0;
    for (let w = 0; w < RECI; w++) d += popcount(ix.bitovi[o + w] ^ q[w]);
    rast[i] = d;
    hist[d]++;
  }
  // prag: najmanje rastojanje do kog ima bar n kandidata (brojanjem, bez sortiranja svih).
  // Ograničen na DIM, pa vektori drugih akata (rast = DIM + 1) nikad ne ulaze.
  let prag = 0;
  for (let zbir = 0; prag <= DIM; prag++) { zbir += hist[prag]; if (zbir >= n) break; }
  if (prag > DIM) prag = DIM;
  // dva prolaza: svi strogo bliži od praga, pa na samom pragu do n
  const out: number[] = [];
  for (let i = 0; i < ix.broj; i++) if (rast[i] < prag) out.push(i);
  for (let i = 0; i < ix.broj && out.length < n; i++) if (rast[i] === prag) out.push(i);
  out.sort((a, b) => rast[a] - rast[b]);
  return out;
}

/** Pun postupak: Hamming kandidati, pa int8 preračunavanje iz D1. Vraća ID-jeve odredbi. */
export async function pretraziVektore(db: D1Database, ix: VektorskiIndeks, upit: ArrayLike<number>, k: number, aktId?: string): Promise<{ id: string; skor: number }[]> {
  let akt: number | undefined;
  if (aktId !== undefined) {
    akt = ix.aktiImena.indexOf(aktId);
    if (akt < 0) return [];
  }
  const kand = hammingKandidati(ix, upit, Math.max(KANDIDATA, k * 10), akt);
  if (kand.length === 0) return [];
  const redovi = (await db
    .prepare("SELECT ord, odredba_id, skala, int8 FROM vektori WHERE ord IN (SELECT value FROM json_each(?1))")
    .bind(JSON.stringify(kand))
    .all<{ ord: number; odredba_id: string; skala: number; int8: unknown }>()).results;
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
