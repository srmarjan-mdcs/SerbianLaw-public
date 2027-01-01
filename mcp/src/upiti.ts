// Zajednička logika za MCP alate i JSON API. Server vraća tekst i citate,
// ne tumači propise.

import { aktiSinonima, ftsUpit, normalizuj, sinonimiUpita } from "./normalizacija";
import { jePreopterecenje, sPonavljanjem } from "./d1";
import { izvuciIzvode } from "./izvodi";
import { lazniVektor, normalizujVektor, otisakVektora, pretraziVektore, vektorskiIndeks } from "./vektori";

export interface KorpusEnv {
  KORPUS: D1Database;
  VEKTORI?: VectorizeIndex;
  /** R2 bucket serbianlaw-vektori: vektorski indeks u jednom objektu (vektori_meta.r2_kljuc). */
  VEKTORI_R2?: R2Bucket;
  AI?: Ai;
  /** Mora biti isti model kojim su napravljeni vektori (skripte/vektori.py --model). */
  EMBEDDING_MODEL?: string;
  /** Odakle semantička pretraga: "d1" (vektori sa laptopa u D1) ili "vectorize". Podrazumevano d1 ako su vektori u bazi. */
  SEMANTIKA?: string;
  /** Samo lokalni testovi: vektor upita bez modela (skripte/vektori_lokalno.py --lazni). */
  LAZNI_EMBEDDING?: string;
  /** Težina tekstualne (FTS) liste u hibridnom RRF-u; semantička ima težinu 1. */
  TEZINA_TEKSTA?: string;
  /** Režim pretrage kad ga upit ne navede: semanticki | hibrid | tekst. */
  PODRAZUMEVANI_REZIM?: string;
}

export type Semantika = "d1" | "vectorize";

export const EMBEDDING_MODEL = "@cf/baai/bge-m3";
const GITHUB = "https://github.com/srmarjan-mdcs/SerbianLaw-public/blob/main/";

export const NAPOMENA =
  "Prečišćeni tekstovi su nezvanični; merodavan je tekst objavljen u Službenom glasniku RS. " +
  "Server daje tekst i citate, ne pravno tumačenje.";

export class GreskaUpita extends Error {
  constructor(public kod: "nije_pronadjeno" | "neispravan_unos", poruka: string) {
    super(poruka);
  }
}

// --------------------------------------------------------------------------- tipovi redova

interface AktRed {
  id: string;
  naziv: string;
  vrsta: string;
  polozaj: number;
  donosilac: string | null;
  status: string | null;
  verzija: string;
  vrsta_teksta: string | null;
  eli: string | null;
  pis_url: string | null;
  izvor_url: string;
  preuzeto: string;
  putanja: string;
}

interface GlasnikRed {
  akt_id: string;
  redosled: number;
  broj: string;
  opis: string | null;
  datum_objave: string | null;
  stupanje_na_snagu: string | null;
  stupanje_izvor: string | null;
  primena_napomena: string | null;
  primena_odredba: string | null;
}

interface OdredbaRed {
  rb: number;
  id: string;
  akt_id: string;
  clan_id: string;
  nivo: "clan" | "stav" | "tacka";
  clan: string;
  stav: number | string | null;
  tacka: number | null;
  samostalni_glasnik: string | null;
  naslov: string | null;
  glava: string | null;
  tekst: string;
  sidro: string | null;
  vektor_id: string | null;
}

export interface Citat {
  id: string;
  oznaka: string;
  akt: string;
  naziv_akta: string;
  clan: string;
  stav: number | string | null;
  tacka: number | null;
  glasnik: string;
  verzija_teksta: string;
  eli: string | null;
  pis_url: string | null;
  izvor_url: string;
  repo_url: string;
}

// --------------------------------------------------------------------------- stanje baze

export interface Stanje {
  azurirano: string | null;
  najnoviji_glasnik: string | null;
  najnoviji_glasnik_datum: string | null;
  opis: string;
}

// Keš po izolatu sa kratkim TTL-om: posle ažuriranja samo podataka (bez
// novog deploy-a Workera) topli izolati vide novo stanje najkasnije za 5 min.
export const KES_TTL_MS = 5 * 60_000;

function kesiraj<T>(kes: WeakMap<D1Database, { do: number; vrednost: Promise<T> }>, db: D1Database, ucitaj: () => Promise<T>): Promise<T> {
  const sada = Date.now();
  const s = kes.get(db);
  if (s && s.do > sada) return s.vrednost;
  const vrednost = ucitaj();
  kes.set(db, { do: sada + KES_TTL_MS, vrednost });
  vrednost.catch(() => kes.delete(db));
  return vrednost;
}

const kesStanja = new WeakMap<D1Database, { do: number; vrednost: Promise<Record<string, string | null>> }>();

function metaBaze(db: D1Database): Promise<Record<string, string | null>> {
  return kesiraj(kesStanja, db, () =>
    sPonavljanjem(() => db.prepare("SELECT kljuc, vrednost FROM meta").all<{ kljuc: string; vrednost: string | null }>())
      .then((r) => Object.fromEntries(r.results.map((x) => [x.kljuc, x.vrednost]))));
}

/** Kratko stanje ažurnosti koje ide uz svaki odgovor. */
export async function stanje(db: D1Database): Promise<Stanje> {
  const m = await metaBaze(db);
  return {
    azurirano: m.azurirano ?? null,
    najnoviji_glasnik: m.najnoviji_glasnik ?? null,
    najnoviji_glasnik_datum: m.najnoviji_glasnik_datum ?? null,
    opis: `Baza ažurirana ${m.azurirano ?? "?"}; najnoviji „Sl. glasnik RS“ u korpusu: br. ${m.najnoviji_glasnik ?? "?"}` +
      (m.najnoviji_glasnik_datum ? ` (${m.najnoviji_glasnik_datum})` : "") +
      (m.pracenje_glasnika ? `; Glasnik pregledan zaključno sa br. ${m.pracenje_glasnika}` : "") +
      ". Izmene objavljene posle toga nisu uključene.",
  };
}

/** Detaljno stanje baze (alat stanje_baze, /api/v1/stanje). */
export async function stanjeBaze(env: KorpusEnv) {
  const db = env.KORPUS;
  const m = await metaBaze(db);
  const { akti, glasnici } = await aktiIGlasnici(db);
  const vektori = await otisakVektora(db);
  return {
    ...(await stanje(db)),
    izgradjeno: m.izgradjeno ?? null,
    git_commit: m.git_commit ?? null,
    // izdanje: sajt (stanje.json), tekst u D1 i vektori moraju imati isti otisak (skripte/objavi.py)
    otisak_korpusa: m.otisak_korpusa ?? null,
    otisak_ulaza: m.otisak_ulaza ?? null,
    otisak_vektora: vektori,
    vektori_uskladjeni: m.otisak_korpusa != null && vektori === m.otisak_korpusa,
    pracenje_glasnika: m.pracenje_glasnika ?? null,
    pracenje_napomena: m.pracenje_glasnika
      ? `Službeni glasnik je pregledan zaključno sa br. ${m.pracenje_glasnika}.`
      : "Automatsko praćenje svakog broja Službenog glasnika još nije uključeno; ažurnost je data po aktu (datum preuzimanja i poslednji glasnik akta).",
    akti: [...akti.values()].map((a) => {
      const g = glasnici.get(a.id) ?? [];
      return {
        id: a.id,
        naziv: a.naziv,
        tekst_zakljucno_sa_glasnikom: a.verzija,
        datum_objave_tog_glasnika: g.find((x) => x.broj === a.verzija)?.datum_objave ?? null,
        preuzeto: a.preuzeto,
        izvor: a.izvor_url,
      };
    }),
    embedding_model: m.embedding_model ?? null,
    napomena: NAPOMENA,
  };
}

// --------------------------------------------------------------------------- keš akata

type AktiIGlasnici = { akti: Map<string, AktRed>; glasnici: Map<string, GlasnikRed[]> };
const kesAkata = new WeakMap<D1Database, { do: number; vrednost: Promise<AktiIGlasnici> }>();

function aktiIGlasnici(db: D1Database): Promise<AktiIGlasnici> {
  return kesiraj(kesAkata, db, async () => {
      const [a, g] = await sPonavljanjem(() => db.batch([
        db.prepare("SELECT * FROM akti ORDER BY polozaj, id"),
        db.prepare("SELECT * FROM glasnici ORDER BY akt_id, redosled"),
      ]));
      const akti = new Map((a.results as unknown as AktRed[]).map((r) => [r.id, r]));
      const glasnici = new Map<string, GlasnikRed[]>();
      for (const r of g.results as unknown as GlasnikRed[]) {
        if (!glasnici.has(r.akt_id)) glasnici.set(r.akt_id, []);
        glasnici.get(r.akt_id)!.push(r);
      }
      return { akti, glasnici };
  });
}

// --------------------------------------------------------------------------- citati

function glasnikOznaka(gl: GlasnikRed[]): string {
  const brojevi = gl.map((g) => g.broj);
  if (brojevi.length === 0) return "";
  const lista = brojevi.length === 1 ? brojevi[0] : `${brojevi.slice(0, -1).join(", ")} i ${brojevi.at(-1)}`;
  return `„Sl. glasnik RS“, br. ${lista}`;
}

/** Osnovna jedinica odredbe: „član 5.“, a kod akata bez članova „tačka 5.“, „odeljak II, tačka 1.“ ili „tekst akta“. */
export function jedinicaOdredbe(o: Pick<OdredbaRed, "id" | "clan">): string {
  const deo = o.id.split("/")[1] ?? "";
  if (deo === "tekst") return "tekst akta";
  if (deo.startsWith("odl-")) return `odeljak ${o.clan}.`;
  if (!deo.startsWith("tac-")) return `član ${o.clan}.`;
  const crta = o.clan.lastIndexOf("-");
  return crta < 0 ? `tačka ${o.clan}.` : `odeljak ${o.clan.slice(0, crta)}, tačka ${o.clan.slice(crta + 1)}.`;
}

/** Drugo i dalja pojavljivanja istog broja u aktu (aneks, dodatak) imaju id „cl-4-p2“; vidi alati/ingest.py. */
export function oznakaPonavljanja(id: string): string {
  const m = /\/(?:cl|tac|odl)-[^/]+-p(\d+)(?:\/|$)/.exec(id);
  return m ? ` (${m[1]}. pojavljivanje u tekstu)` : "";
}

function oznakaOdredbe(akt: AktRed, o: Pick<OdredbaRed, "id" | "clan" | "stav" | "tacka" | "samostalni_glasnik">): string {
  let s = o.samostalni_glasnik
    ? `${akt.naziv}, samostalni član ${o.clan}. zakona o izmenama („Sl. glasnik RS“, br. ${o.samostalni_glasnik})`
    : `${akt.naziv}, ${jedinicaOdredbe(o)}`;
  s += oznakaPonavljanja(o.id);
  if (o.stav) s += ` stav ${o.stav}.`;
  if (o.tacka) s += ` tačka ${o.tacka})`;
  return s;
}

async function citat(db: D1Database, o: OdredbaRed): Promise<Citat> {
  const { akti, glasnici } = await aktiIGlasnici(db);
  const akt = akti.get(o.akt_id)!;
  return {
    id: o.id,
    oznaka: oznakaOdredbe(akt, o),
    akt: akt.id,
    naziv_akta: akt.naziv,
    clan: o.clan,
    stav: o.stav,
    tacka: o.tacka,
    glasnik: glasnikOznaka(glasnici.get(akt.id) ?? []),
    verzija_teksta: `${akt.vrsta_teksta ?? "tekst"} zaključno sa br. ${akt.verzija}`,
    eli: akt.eli,
    pis_url: akt.pis_url,
    izvor_url: akt.izvor_url,
    repo_url: `${GITHUB}${akt.putanja}/tekst.md${o.sidro ? "#" + o.sidro : ""}`,
  };
}

// --------------------------------------------------------------------------- razrešavanje odredbe

export interface AdresaOdredbe {
  id?: string;
  akt?: string;
  clan?: string;
  stav?: number | string;
  tacka?: number;
}

export async function nadjiAkt(db: D1Database, upit: string): Promise<AktRed> {
  const { akti } = await aktiIGlasnici(db);
  const direktno = akti.get(upit.trim().toLowerCase());
  if (direktno) return direktno;
  const n = normalizuj(upit);
  const kandidati = [...akti.values()].filter((a) => {
    const naziv = normalizuj(a.naziv);
    return naziv === n || naziv.includes(n) || (n === "ustav" && a.vrsta === "ustav");
  });
  if (kandidati.length === 1) return kandidati[0];
  if (kandidati.length > 1) {
    const tacno = kandidati.find((a) => normalizuj(a.naziv) === n);
    if (tacno) return tacno;
    throw new GreskaUpita("neispravan_unos", `Više akata odgovara nazivu „${upit}“: ${kandidati.map((a) => a.id).join(", ")}`);
  }
  throw new GreskaUpita("nije_pronadjeno", `Akt „${upit}“ nije u korpusu. Dostupni: ${[...akti.keys()].join(", ")}`);
}

/** Broj stava kao u aktu: „2“, „21a“. */
export const OZNAKA_STAVA = /^[1-9]\d{0,2}[a-zčćđšž]?$/;

export async function odrediId(db: D1Database, a: AdresaOdredbe): Promise<string> {
  if (a.id) return a.id.trim();
  if (!a.akt || !a.clan) throw new GreskaUpita("neispravan_unos", "Navedite `id` (npr. zinp/cl-60/st-2) ili `akt` i `clan`.");
  const akt = await nadjiAkt(db, a.akt);
  const broj = a.clan.replace(/\.$/, "").trim();
  // akt bez članova: broj je tačka ili rimski odeljak (tac-3, odl-II)
  const r = await sPonavljanjem(() => db.prepare("SELECT id FROM odredbe WHERE id IN (?1, ?2, ?3, ?4) LIMIT 1")
    .bind(`${akt.id}/cl-${broj}`, `${akt.id}/tac-${broj}`, `${akt.id}/odl-${broj}`, `${akt.id}/${broj}`).first<{ id: string }>());
  let id = r?.id ?? `${akt.id}/cl-${broj}`;
  if (a.stav) id += `/st-${a.stav}`;
  if (a.stav && a.tacka) id += `/t-${a.tacka}`;
  return id;
}

async function odredba(db: D1Database, id: string): Promise<OdredbaRed> {
  const r = await db.prepare("SELECT * FROM odredbe WHERE id = ?").bind(id).first<OdredbaRed>();
  if (!r) throw new GreskaUpita("nije_pronadjeno", `Odredba ${id} nije u korpusu.`);
  return r;
}

// --------------------------------------------------------------------------- važenje

export interface Vazenje {
  datum: string;
  status: "na_snazi" | "akt_nije_bio_na_snazi" | "tekst_za_datum_nije_u_korpusu" | "nepoznato";
  tekst_iz_korpusa_vazi: boolean | null;
  /** Od kog dana važi tekst iz korpusa (stupanje na snagu poslednje izmene), ako je poznato. */
  tekst_vazi_od: string | null;
  obrazlozenje: string;
  stupanje_na_snagu: { glasnik: string; datum: string | null; izvor: string | null }[];
  odlozena_primena: { glasnik: string; odredba: string | null; tekst: string }[];
}

const ISO_RE = /^\d{4}-\d{2}-\d{2}$/;

export function danas(): string {
  return new Date().toISOString().slice(0, 10);
}

function proveriDatum(datum: string | undefined): string {
  const d = datum ?? danas();
  if (!ISO_RE.test(d) || Number.isNaN(Date.parse(d))) throw new GreskaUpita("neispravan_unos", `Datum mora biti u obliku GGGG-MM-DD, a ne „${d}“.`);
  return d;
}

async function vazenjeAkta(db: D1Database, aktId: string, datum: string): Promise<Vazenje> {
  const { akti, glasnici } = await aktiIGlasnici(db);
  const akt = akti.get(aktId)!;
  const gl = glasnici.get(aktId) ?? [];
  const prvi = gl[0];
  const poslednji = gl.at(-1);
  const stupanje = gl.map((g) => ({ glasnik: g.broj, datum: g.stupanje_na_snagu, izvor: g.stupanje_izvor }));
  const odlozena = gl
    .filter((g) => g.primena_napomena)
    .map((g) => ({ glasnik: g.broj, odredba: g.primena_odredba, tekst: g.primena_napomena! }));
  const vaziOd = poslednji?.broj === akt.verzija ? poslednji.stupanje_na_snagu : null;
  const osnova = { datum, tekst_vazi_od: vaziOd, stupanje_na_snagu: stupanje, odlozena_primena: odlozena };

  const pocetak = prvi?.stupanje_na_snagu ?? prvi?.datum_objave ?? null;
  if (pocetak && datum < pocetak) {
    return {
      ...osnova,
      status: "akt_nije_bio_na_snazi",
      tekst_iz_korpusa_vazi: false,
      obrazlozenje: `${akt.naziv} (${prvi.broj}) ${prvi.stupanje_na_snagu ? "stupio je na snagu" : "objavljen je"} ${pocetak}, posle traženog datuma.`,
    };
  }
  if (vaziOd && datum >= vaziOd) {
    const posle = datum > akt.preuzeto
      ? ` Traženi datum je posle preuzimanja teksta (${akt.preuzeto}); kasnije izmene nisu u korpusu.`
      : "";
    return {
      ...osnova,
      status: "na_snazi",
      tekst_iz_korpusa_vazi: true,
      obrazlozenje: `Tekst u korpusu (zaključno sa ${akt.verzija}) važi najkasnije od ${vaziOd} (stupanje na snagu poslednje izmene).${posle}` +
        odlozenaNaDatum(odlozena, datum),
    };
  }
  if (vaziOd && datum < vaziOd) {
    return {
      ...osnova,
      status: "tekst_za_datum_nije_u_korpusu",
      tekst_iz_korpusa_vazi: null,
      obrazlozenje: `Akt je bio na snazi, ali tekst u korpusu važi tek od ${vaziOd}. Raniji tekst nije u korpusu za sve odredbe, pa tekst na traženi dan može biti drugačiji.`,
    };
  }
  return {
    ...osnova,
    status: "nepoznato",
    tekst_iz_korpusa_vazi: null,
    obrazlozenje: `Datum stupanja na snagu poslednje izmene (${akt.verzija}) nije u korpusu, pa se ne može utvrditi da li tekst iz korpusa važi na ${datum}.`,
  };
}

const MESECI: Record<string, string> = { // genitiv: „od 1. januara 2028.“
  januara: "01", februara: "02", marta: "03", aprila: "04", maja: "05", juna: "06",
  jula: "07", avgusta: "08", septembra: "09", oktobra: "10", novembra: "11", decembra: "12",
};

/** Datumi „od 1. januara 2028. godine“ iz odredbe o odloženoj primeni. */
export function datumiPrimene(tekst: string): string[] {
  const out: string[] = [];
  for (const m of tekst.matchAll(/od (\d{1,2})\. ([a-z]+) (\d{4})\./g)) {
    const mesec = MESECI[m[2]];
    if (mesec) out.push(`${m[3]}-${mesec}-${m[1].padStart(2, "0")}`);
  }
  return out;
}

export function odlozenaNaDatum(odlozena: Vazenje["odlozena_primena"], datum: string): string {
  const opis = (l: Vazenje["odlozena_primena"]) => l.map((o) => `${o.odredba ?? o.glasnik}: ${o.tekst}`).join(" ");
  const buduce = odlozena.filter((o) => datumiPrimene(o.tekst).some((d) => d > datum));
  // bez kalendarskog datuma (npr. „po isteku šest meseci“, „od raspisivanja narednih izbora“)
  const nepoznate = odlozena.filter((o) => datumiPrimene(o.tekst).length === 0);
  let s = "";
  if (buduce.length)
    s += ` Pažnja: deo izmena se primenjuje kasnije (${opis(buduce)}); ` +
      "tekst tih odredbi u korpusu je novi, a do tog dana se primenjuje raniji tekst.";
  if (nepoznate.length)
    s += ` Proverite odredbe o odloženoj primeni; datum početka nije kalendarski određen (${opis(nepoznate)}).`;
  if (!s && odlozena.length) s = " Odložena primena delova izmena je već počela.";
  return s;
}

/** Kratak opis važenja akta za pretragu (bez spiska svih glasnika). */
async function vazenjeUkratko(db: D1Database, aktId: string, datum: string) {
  const v = await vazenjeAkta(db, aktId, datum);
  return { status: v.status, tekst_vazi_od: v.tekst_vazi_od, obrazlozenje: v.obrazlozenje };
}

// --------------------------------------------------------------------------- tekst na dan

interface VerzijaRed {
  odredba_id: string;
  verzija: string;
  vazi_od: string | null;
  vazi_od_tacno: number;
  vazi_do: string | null;
  /** Dan od kog odredbe pouzdano nema u aktu; null: ostala je ili se ne zna. */
  nema_od?: string | null;
  tekst_hash: string;
  /** NULL: isti kao važeći tekst odredbe. */
  tekst: string | null;
}

/** Sve verzije datih odredbi i njihovih delova (član → stavovi i tačke, i oni kojih više nema u aktu). */
async function verzijeOdredaba(db: D1Database, ids: string[]): Promise<Map<string, VerzijaRed[]>> {
  const redovi = (await sPonavljanjem(() => db.prepare(
    "SELECT v.* FROM json_each(?1) j " +
    // CROSS JOIN zadržava redosled: bez njega SQLite čita celu tabelu verzije umesto dva opsega indeksa
    "CROSS JOIN verzije v ON v.odredba_id = j.value OR (v.odredba_id >= j.value || '/' AND v.odredba_id < j.value || '0') " +
    "ORDER BY v.odredba_id, v.vazi_od DESC",
  ).bind(JSON.stringify(ids)).all<VerzijaRed>())).results;
  const out = new Map<string, VerzijaRed[]>();
  for (const v of redovi) {
    const l = out.get(v.odredba_id) ?? [];
    if (!l.some((x) => x.verzija === v.verzija)) l.push(v);
    out.set(v.odredba_id, l);
  }
  return out;
}

/** Verzija koja važi na dan (interval [vazi_od, vazi_do)); `poznato` = false kad je tekst na taj dan nepoznat. */
export function verzijaNaDan<T extends { vazi_od: string | null; vazi_od_tacno: number; vazi_do: string | null; nema_od?: string | null }>(
  lista: T[], datum: string,
): { verzija: T | null; poznato: boolean } {
  const v = lista.find((x) => (x.vazi_od === null || x.vazi_od <= datum) && (x.vazi_do === null || datum < x.vazi_do));
  if (v) return { verzija: v, poznato: v.vazi_od !== null };
  if (!lista.length) return { verzija: null, poznato: false };
  // posle brisanja: odredbe nema, osim ako je kasnije ponovo dodata, a dan dodavanja nije tačno poznat
  const pre = lista.filter((x) => x.vazi_od !== null && x.vazi_od <= datum);
  const posle = lista.filter((x) => x.vazi_od !== null && x.vazi_od > datum);
  if (pre.length) {
    const poslednja = pre.reduce((a, b) => ((a.vazi_do ?? "") >= (b.vazi_do ?? "") ? a : b));
    return { verzija: null, poznato: !!poslednja.nema_od && poslednja.nema_od <= datum && posle.every((x) => x.vazi_od_tacno === 1) };
  }
  // pre prve poznate verzije: odredba nije postojala samo ako je tačno poznato kada je nastala
  const prva = lista.reduce((a, b) => ((a.vazi_od ?? "") <= (b.vazi_od ?? "") ? a : b));
  return { verzija: null, poznato: !!prva.vazi_od && datum < prva.vazi_od && prva.vazi_od_tacno === 1 };
}

function bezTeksta({ odredba_id: _o, tekst: _t, nema_od: _n, ...ostatak }: VerzijaRed) {
  return ostatak;
}

interface NaDan {
  /** Da li je tekst na traženi dan poznat iz verzija u korpusu. */
  poznato: boolean;
  tekst: string | null;
  stavovi: { id: string; stav: number | string | null; tekst: string }[];
  /** Verzija (glasnik) po kojoj je tekst naveden, ako je ranija od važeće. */
  ranija: VerzijaRed | null;
  /** Od kog dana najkasnije važi današnji tekst (najkasniji datum među delovima). */
  vazi_od: string | null;
}

/** Oznaka stava iz ID-ja: broj, a tekst samo za stav sa slovom („21a“), kao u koloni `stav`. */
export const oznakaStava = (id: string): number | string | null => {
  const o = id.match(/\/st-(\d+[a-zčćđšž]?)$/)?.[1];
  return o === undefined ? null : /^\d+$/.test(o) ? Number(o) : o;
};
const brojStava = (id: string) => Number(id.match(/\/st-(\d+)[a-zčćđšž]?$/)?.[1] ?? 0);

/** Tekst odredbe na dan, za odredbe koje imaju raniju verziju, a za dane pre poslednje izmene akta (`aktVaziOd`) i
 * za one čiji datum znamo po članu (izmena ih nije dirala); inače null (važi pravilo po aktu). */
export function odredbaNaDan(o: Pick<OdredbaRed, "id" | "nivo">, sve: Map<string, VerzijaRed[]>, vazeci: Map<string, string>, datum: string,
  aktVaziOd: string | null = null): NaDan | null {
  const delovi = o.nivo === "clan"
    ? [...sve.keys()].filter((id) => id.startsWith(o.id + "/") && /\/st-\d+[a-zčćđšž]?$/.test(id)).sort((a, b) => brojStava(a) - brojStava(b))
    : [o.id];
  const liste = delovi.map((id) => sve.get(id) ?? []);
  const poClanu = (v: VerzijaRed) => v.vazi_od !== null && v.vazi_od !== aktVaziOd &&
    // drugi uslov: član menjan i posle poslednje izmene akta (usklađeni iznosi), dan između te dve izmene
    (aktVaziOd === null || datum < aktVaziOd || datum < v.vazi_od);
  if (!liste.some((l) => l.some((v) => v.tekst !== null || v.vazi_od_tacno === 1 || poClanu(v)))) return null;
  const izbor = delovi.map((id, i) => ({ id, ...verzijaNaDan(liste[i], datum) }));
  const poznato = izbor.every((x) => x.poznato);
  const vaze = izbor.filter((x) => x.verzija);
  const stavovi = vaze.map((x) => ({ id: x.id, stav: oznakaStava(x.id), tekst: x.verzija!.tekst ?? vazeci.get(x.id) ?? "" }));
  return {
    poznato,
    tekst: poznato && stavovi.length ? stavovi.map((s) => s.tekst).join("\n") : null,
    stavovi: poznato ? stavovi : [],
    ranija: vaze.find((x) => x.verzija!.tekst !== null)?.verzija ?? null,
    vazi_od: liste.flat().filter((v) => v.vazi_do === null).reduce<string | null>((m, v) => (v.vazi_od && (!m || v.vazi_od > m) ? v.vazi_od : m), null),
  };
}

function obrazlozenjeNaDan(n: NaDan, datum: string): { status: Vazenje["status"]; tekst_iz_korpusa_vazi: boolean | null; obrazlozenje: string; tekst_vazi_od?: string } {
  const od = n.vazi_od ? { tekst_vazi_od: n.vazi_od } : {};
  if (!n.poznato)
    return { ...od, status: "tekst_za_datum_nije_u_korpusu", tekst_iz_korpusa_vazi: null,
      obrazlozenje: `Ova odredba je menjana, a njen tekst na dan ${datum} nije u korpusu.` +
        (n.vazi_od && datum < n.vazi_od ? ` Sadašnji tekst važi najkasnije od ${n.vazi_od}.` : "") };
  if (n.tekst === null)
    return { status: "akt_nije_bio_na_snazi", tekst_iz_korpusa_vazi: false,
      obrazlozenje: `Ova odredba nije postojala u aktu na dan ${datum}.` };
  if (n.ranija)
    return { status: "na_snazi", tekst_iz_korpusa_vazi: true,
      obrazlozenje: `Na dan ${datum} važio je raniji tekst ove odredbe (zaključno sa ${n.ranija.verzija}), koji prestaje da važi ${n.ranija.vazi_do}; naveden je taj tekst.` };
  return { ...od, status: "na_snazi", tekst_iz_korpusa_vazi: true,
    obrazlozenje: `Tekst ove odredbe u korpusu važio je i na dan ${datum}` + (n.vazi_od && n.vazi_od <= datum ? ` (najkasnije od ${n.vazi_od}).` : ".") };
}

// --------------------------------------------------------------------------- alati

export async function listaAkata(env: KorpusEnv) {
  const { akti, glasnici } = await aktiIGlasnici(env.KORPUS);
  return {
    akti: [...akti.values()].map((a) => ({
      id: a.id,
      naziv: a.naziv,
      vrsta: a.vrsta,
      status: a.status,
      glasnik: glasnikOznaka(glasnici.get(a.id) ?? []),
      verzija: a.verzija,
      pis_url: a.pis_url,
    })),
    napomena: NAPOMENA,
  };
}

export interface PretragaUlaz {
  upit: string;
  akt?: string;
  rezim?: "hibrid" | "tekst" | "semanticki";
  limit?: number;
  /** Za poređenje izvora vektora (API parametar `vektori`). */
  semantika?: Semantika;
  /** Za prvih N rezultata vrati ceo tekst stava umesto isečka (podrazumevano 0). */
  ceo_tekst?: number;
  /** Dodaj važenje svakog akta iz rezultata na dati datum (podrazumevano ne). */
  vazenje?: boolean;
  datum?: string;
}

interface Pogodak {
  odredba: OdredbaRed;
  skor: number;
  izvori: string[];
}

const BOOST_SINONIMA = 1.2;
/** Ustav i zakoni (polozaj ≤ 3) ispred podzakonskog akta sa sličnim bm25 skorom: podzakonskih akata je
 * deset puta više, a često samo ponavljaju zakon. Na zlatnom skupu MRR teksta raste sa 0,30 na 0,39
 * (1,1 do 1,5 daje isto), a odgovor koji je samo u podzakonskom aktu i dalje pobeđuje. */
const BOOST_ZAKONA = 1.2;
const POLOZAJ_ZAKONA = 3;
/** Isto za semantičku pretragu, kao dodatak na kosinus: na 91 pitanju (test/siri_upiti.json i
 * test/zlatni_upiti.json) tačna odredba je u prvih 10 kod 80 umesto 78; veći dodatak kvari pitanja o
 * podzakonskim aktima (skripte/oceni_siroko.py). */
const DODATAK_ZAKONA = 0.02;

async function ftsPretraga(db: D1Database, upit: string, aktId: string | undefined, limit: number): Promise<OdredbaRed[]> {
  // Grupa sinonima vezana za akte (npr. „potpis“ → „izjave birača“ u izbornim zakonima): pogodak iz tih
  // akata dobija BOOST_SINONIMA u bm25, da slučajno poklapanje reči u drugom propisu (kojih je sve više
  // kako korpus raste) ne potisne odgovor sa skoro istim skorom.
  const prednost = aktId ? new Set<string>() : aktiSinonima(upit);
  const { akti } = await aktiIGlasnici(db);
  const run = async (q: string) => {
    // Bez filtera akta prvo se rangira i seče u FTS-u, pa se čita samo tih nekoliko odredaba. Spajanje pre
    // ORDER BY čita svaki pogodak (česte reči: 33.000 redova), što na hladnoj bazi traje duže od 5 s.
    const sql = aktId
      ? "SELECT o.*, bm25(odredbe_fts, 1.0, 1.5) AS skor_fts FROM odredbe_fts f JOIN odredbe o ON o.rb = f.rowid " +
        "WHERE odredbe_fts MATCH ?1 AND o.akt_id = ?3 ORDER BY skor_fts LIMIT ?2"
      : "SELECT o.*, t.skor_fts FROM (SELECT rowid AS rb, bm25(odredbe_fts, 1.0, 1.5) AS skor_fts FROM odredbe_fts " +
        "WHERE odredbe_fts MATCH ?1 ORDER BY skor_fts LIMIT ?2) t JOIN odredbe o ON o.rb = t.rb ORDER BY t.skor_fts";
    // boost se računa posle SQL-a, pa se uzima šire: zakon ili akt iz grupe sinonima odmah ispod
    // granice ne sme biti odsečen pre nego što ga boost podigne
    const sqlLimit = aktId ? limit : limit * 3;
    const st = aktId ? db.prepare(sql).bind(q, sqlLimit, aktId) : db.prepare(sql).bind(q, sqlLimit);
    const redovi = (await sPonavljanjem(() => st.all<OdredbaRed & { skor_fts: number }>())).results;
    // bm25 je negativan: manji je bolji
    const skor = (r: OdredbaRed & { skor_fts: number }) => r.skor_fts
      * (prednost.has(r.akt_id) ? BOOST_SINONIMA : 1)
      * (!aktId && (akti.get(r.akt_id)?.polozaj ?? 9) <= POLOZAJ_ZAKONA ? BOOST_ZAKONA : 1);
    return redovi
      .map((r, i) => ({ r, i, s: skor(r) }))
      .sort((a, b) => a.s - b.s || a.i - b.i)
      .slice(0, limit)
      .map(({ r }) => {
        const { skor_fts: _, ...odredba } = r;
        return odredba as OdredbaRed;
      });
  };
  const i = ftsUpit(upit, "AND", aktId);
  if (!i) return [];
  const rez = await run(i);
  if (rez.length >= Math.min(3, limit)) return rez;
  const ili = ftsUpit(upit, "OR", aktId)!;
  const dodatno = await run(ili);
  const vidjeno = new Set(rez.map((r) => r.id));
  return [...rez, ...dodatno.filter((r) => !vidjeno.has(r.id))].slice(0, limit);
}

async function vektorUpita(env: KorpusEnv, upit: string): Promise<Float32Array> {
  if (env.AI) {
    const emb = (await env.AI.run((env.EMBEDDING_MODEL || EMBEDDING_MODEL) as any, { text: [upit] } as any)) as unknown as { data: number[][] };
    return normalizujVektor(emb.data[0]);
  }
  if (env.LAZNI_EMBEDDING === "1") return lazniVektor(upit);
  throw new Error("Workers AI nije povezan");
}

async function vektorskaPretraga(
  env: KorpusEnv, upit: string, aktId: string | undefined, limit: number, zeljena?: Semantika,
): Promise<{ redovi: OdredbaRed[]; semantika: Semantika; indeks?: "r2" | "d1" }> {
  const zeljenaSem = zeljena ?? (env.SEMANTIKA === "vectorize" ? "vectorize" : undefined);
  const ix = zeljenaSem === "vectorize" ? null : await vektorskiIndeks(env.KORPUS, env.VEKTORI_R2);
  const semantika: Semantika = zeljenaSem ?? (ix ? "d1" : "vectorize");
  let ids: string[];
  if (semantika === "d1") {
    if (!ix) throw new Error("vektori nisu učitani u bazu (skripte/vektori_lokalno.py)");
    // vektori stavova i vektor upita moraju biti iz istog modela
    const modelUpita = env.AI ? env.EMBEDDING_MODEL || EMBEDDING_MODEL : env.LAZNI_EMBEDDING === "1" ? null : undefined;
    if (modelUpita !== undefined && ix.model !== modelUpita)
      throw new Error(`vektori u bazi su iz modela ${ix.model ?? "test (--lazni)"}, a upit iz ${modelUpita ?? "test (--lazni)"}`);
    const { akti } = await aktiIGlasnici(env.KORPUS);
    const dodatak = (id: string) => ((akti.get(id)?.polozaj ?? 9) <= POLOZAJ_ZAKONA ? DODATAK_ZAKONA : 0);
    ids = (await pretraziVektore(env.KORPUS, ix, await vektorUpita(env, upit), Math.min(limit, 50), aktId, aktId ? undefined : dodatak)).map((r) => r.id);
    if (ids.length === 0) return { redovi: [], semantika, indeks: ix.izvor };
    const redovi = (await sPonavljanjem(() => env.KORPUS.prepare("SELECT * FROM odredbe WHERE id IN (SELECT value FROM json_each(?1))").bind(JSON.stringify(ids)).all<OdredbaRed>())).results;
    const po = new Map(redovi.map((r) => [r.id, r]));
    return { redovi: ids.map((id) => po.get(id)).filter((r): r is OdredbaRed => !!r), semantika, indeks: ix.izvor };
  }
  if (!env.VEKTORI) throw new Error("Vectorize nije povezan");
  const res = await env.VEKTORI.query(await vektorUpita(env, upit), {
    topK: Math.min(limit, 50),
    ...(aktId ? { filter: { akt: aktId } } : {}),
  });
  ids = res.matches.map((m) => m.id);
  if (ids.length === 0) return { redovi: [], semantika };
  const redovi = (await env.KORPUS.prepare("SELECT * FROM odredbe WHERE vektor_id IN (SELECT value FROM json_each(?1))").bind(JSON.stringify(ids)).all<OdredbaRed>()).results;
  const po = new Map(redovi.map((r) => [r.vektor_id!, r]));
  return { redovi: ids.map((id) => po.get(id)).filter((r): r is OdredbaRed => !!r), semantika };
}

function isecak(tekst: string, upit: string, duzina = 320): string {
  if (tekst.length <= duzina) return tekst;
  const reci = normalizuj(upit).split(" ").filter((r) => r.length >= 4);
  const tn = normalizuj(tekst);
  let poz = 0;
  for (const r of reci) {
    const i = tn.indexOf(r.slice(0, Math.max(4, r.length - 2)));
    if (i >= 0) { poz = i; break; }
  }
  // normalizovan tekst ima približno iste pozicije (dijakritike → 1 znak, đ → 2)
  const start = Math.max(0, Math.min(poz - 80, tekst.length - duzina));
  return (start > 0 ? "…" : "") + tekst.slice(start, start + duzina) + (start + duzina < tekst.length ? "…" : "");
}

/** Koliko korena reči upita (i sinonima) se javlja u tekstu. */
function poklapanje(tekst: string, koreni: string[]): number {
  const tn = " " + normalizuj(tekst);
  return koreni.reduce((s, k) => s + (tn.includes(" " + k) ? 1 : 0), 0);
}

function koreniUpita(upit: string, aktId?: string): string[] {
  const reci = normalizuj([upit, ...sinonimiUpita(upit, aktId)].join(" ")).split(" ").filter((r) => r.length >= 4);
  return [...new Set(reci.map((r) => (/^\d+$/.test(r) ? r : r.slice(0, Math.max(4, r.length - 2)))))];
}

const KOLICINA_RE = /\b(koliko|broj|najmanje|najvise|rok|procen|odsto|dana)/;

/** Tačka stava koja najviše odgovara upitu (za stav sa tačkama). Na pitanje
 * o broju ili roku prednost ima tačka koja sadrži broj. */
function najboljaTacka(tacke: OdredbaRed[], koreni: string[], kolicina: boolean): OdredbaRed | null {
  let naj: OdredbaRed | null = null;
  let max = 0;
  for (const t of tacke) {
    const p = poklapanje(t.tekst, koreni) + (kolicina && /\d/.test(t.tekst.replace(/^\d+\)\s*/, "")) ? 1.5 : 0);
    if (p > max) { max = p; naj = t; }
  }
  return naj;
}

export async function pretrazi(env: KorpusEnv, ulaz: PretragaUlaz) {
  const maxLimit = (ulaz.ceo_tekst ?? 0) === 0 ? 50 : 30;
  const limit = Math.min(Math.max(ulaz.limit ?? 10, 1), maxLimit);
  // Podrazumevano semantički: na zlatnom skupu (bge-m3, laptop) vektori 12/12, MRR 0,61;
  // hibrid sa TEZINA_TEKSTA 0,15: 11/12, MRR 0,50; samo tekst 6/12. Bez vektora pada na tekst.
  const rezim = ulaz.rezim ?? ((env.PODRAZUMEVANI_REZIM as PretragaUlaz["rezim"]) || "semanticki");
  const aktId = ulaz.akt ? (await nadjiAkt(env.KORPUS, ulaz.akt)).id : undefined;
  const napomene: string[] = [];
  const liste: [string, OdredbaRed[]][] = [];
  let semantika: Semantika | null = null;
  let indeks: "r2" | "d1" | undefined;

  if (rezim !== "semanticki") liste.push(["tekst", await ftsPretraga(env.KORPUS, ulaz.upit, aktId, limit * 2)]);
  if (rezim !== "tekst") {
    try {
      // izrazi iz propisa za reči kojih u propisima nema („potpisi“ → „izjave birača“)
      const sin = sinonimiUpita(ulaz.upit, aktId);
      const upitV = sin.length ? `${ulaz.upit} (${sin.join("; ")})` : ulaz.upit;
      const v = await vektorskaPretraga(env, upitV, aktId, limit * 2, ulaz.semantika);
      semantika = v.semantika;
      indeks = v.indeks;
      liste.push(["semanticki", v.redovi]);
    } catch (e) {
      console.error(JSON.stringify({ dogadjaj: "semanticka_pretraga_greska", greska: String((e as Error)?.message ?? e) }));
      napomene.push(jePreopterecenje(e)
        ? "Semantička pretraga je trenutno preopterećena (baza je zauzeta učitavanjem indeksa); rezultati su samo iz tekstualne pretrage. Ponovite upit za nekoliko sekundi."
        : `Semantička pretraga nije dostupna (${(e as Error).message}); rezultati su samo iz tekstualne pretrage.`);
      if (rezim === "semanticki") liste.push(["tekst", await ftsPretraga(env.KORPUS, ulaz.upit, aktId, limit * 2)]);
    }
  }

  // Reciprocal Rank Fusion; tekstualna lista ima manju težinu jer na zlatnom
  // skupu potiskuje dobre semantičke pogotke (skripte/oceni_lokalno.py).
  const tezinaTeksta = semantika ? Number(env.TEZINA_TEKSTA ?? "0.15") : 1;
  const sve = new Map<string, Pogodak>();
  for (const [izvor, lista] of liste) {
    const tezina = izvor === "tekst" ? tezinaTeksta : 1;
    lista.forEach((o, i) => {
      const p = sve.get(o.id) ?? { odredba: o, skor: 0, izvori: [] };
      p.skor += tezina / (60 + i + 1);
      if (!p.izvori.includes(izvor)) p.izvori.push(izvor);
      sve.set(o.id, p);
    });
  }
  const najbolji = [...sve.values()].sort((a, b) => b.skor - a.skor).slice(0, limit);
  const ceo = Math.min(Math.max(ulaz.ceo_tekst ?? 0, 0), limit);

  // tačke stavova iz rezultata (jednim upitom), da isečak pokaže tačku koja odgovara upitu
  const stavovi = najbolji.filter((p) => p.odredba.nivo === "stav").map((p) => p.odredba);
  const stavIds = new Set(stavovi.map((o) => o.id));
  const tackePoStavu = new Map<string, OdredbaRed[]>();
  if (stavovi.length) {
    // po indeksu odredbe_clan: čitaju se samo tačke članova iz rezultata
    const t = (await sPonavljanjem(() => env.KORPUS.prepare(
      "SELECT * FROM odredbe WHERE clan_id IN (SELECT value FROM json_each(?1)) AND nivo = 'tacka' ORDER BY rb",
    ).bind(JSON.stringify([...new Set(stavovi.map((o) => o.clan_id))])).all<OdredbaRed>())).results;
    for (const r of t) {
      const sid = r.id.slice(0, r.id.lastIndexOf("/t-"));
      if (!stavIds.has(sid)) continue;
      if (!tackePoStavu.has(sid)) tackePoStavu.set(sid, []);
      tackePoStavu.get(sid)!.push(r);
    }
  }
  const koreni = koreniUpita(ulaz.upit, aktId);
  const kolicina = KOLICINA_RE.test(normalizuj(ulaz.upit));

  const rezultati = await Promise.all(
    najbolji.map(async (p, i) => {
      const o = p.odredba;
      const tacka = najboljaTacka(tackePoStavu.get(o.id) ?? [], koreni, kolicina);
      const pun = i < ceo;
      let isecakTekst: string | undefined;
      if (!pun) {
        if (tacka) {
          const uvod = o.tekst.split("\n")[0];
          isecakTekst = (uvod.length > 160 ? uvod.slice(0, 160) + "…" : uvod) + " … " + tacka.tekst;
        } else isecakTekst = isecak(o.tekst, ulaz.upit);
      }
      return {
        citat: await citat(env.KORPUS, o),
        naslov_clana: o.naslov,
        ...(pun ? { tekst: o.tekst } : { isecak: isecakTekst }),
        tacka: tacka ? { id: tacka.id, oznaka: oznakaOdredbe((await aktiIGlasnici(env.KORPUS)).akti.get(o.akt_id)!, tacka) } : undefined,
        skor: Number(p.skor.toFixed(5)),
        pronadjeno_preko: p.izvori,
      };
    }),
  );

  let vazenje: Record<string, Awaited<ReturnType<typeof vazenjeUkratko>>> | undefined;
  if (ulaz.vazenje) {
    const datum = proveriDatum(ulaz.datum);
    vazenje = {};
    // aktiIGlasnici je keširan, pa je važenje svih akata iz rezultata jeftino
    for (const a of new Set(najbolji.map((p) => p.odredba.akt_id))) vazenje[a] = await vazenjeUkratko(env.KORPUS, a, datum);
  }

  return {
    upit: ulaz.upit,
    rezim,
    semantika,
    // odakle je vektorski indeks učitan u ovaj izolat (r2 | d1), za dijagnostiku
    vektorski_indeks: indeks,
    rezultati,
    vazenje_akata: vazenje,
    napomene,
    napomena: NAPOMENA,
  };
}

/** Više pravnih pitanja iz jednog slučaja u jednom pozivu. Stav koji je već dat uz ranije pitanje ne ponavlja se. */
export async function pretraziVise(env: KorpusEnv, ulaz: Omit<PretragaUlaz, "upit"> & { upiti: string[] }) {
  const { upiti, ...ostalo } = ulaz;
  const jedinstveni = [...new Set(upiti.map((u) => u.trim()).filter((u) => u.length >= 2))].slice(0, 6); // `upiti` (5) i eventualno `upit`
  if (!jedinstveni.length) throw new GreskaUpita("neispravan_unos", "Lista `upiti` je prazna.");
  const r = await Promise.all(jedinstveni.map((upit) => pretrazi(env, { ...ostalo, upit })));
  return spojiPretrage(r);
}

type Pretraga = Awaited<ReturnType<typeof pretrazi>>;

export function spojiPretrage(r: Pretraga[]) {
  const dato = new Map<string, string>(); // id stava → pitanje uz koje je dat ceo tekst
  const pitanja = r.map((p) => ({
    upit: p.upit,
    rezultati: p.rezultati.map((x) => {
      const ranije = dato.get(x.citat.id);
      if (ranije !== undefined) return { id: x.citat.id, vec_navedeno_uz: ranije };
      if ("tekst" in x) dato.set(x.citat.id, p.upit);
      return x;
    }),
  }));
  return {
    pitanja,
    rezim: r[0].rezim,
    semantika: r[0].semantika,
    vazenje_akata: Object.assign({}, ...r.map((p) => p.vazenje_akata ?? {})) as NonNullable<Pretraga["vazenje_akata"]>,
    napomene: [...new Set(r.flatMap((p) => p.napomene))],
    napomena: NAPOMENA,
  };
}

export async function procitajOdredbu(env: KorpusEnv, adresa: AdresaOdredbe & { datum?: string }) {
  const db = env.KORPUS;
  const datum = proveriDatum(adresa.datum);
  const id = await odrediId(db, adresa);
  const o = await odredba(db, id);
  let vazenje = await vazenjeAkta(db, o.akt_id, datum);
  let delovi: { id: string; stav: number | string | null; tekst: string }[] = [];
  if (o.nivo === "clan") {
    const stavovi = (await db.prepare("SELECT * FROM odredbe WHERE clan_id = ? AND nivo = 'stav' ORDER BY rb").bind(o.id).all<OdredbaRed>()).results;
    delovi = stavovi.map((s) => ({ id: s.id, stav: s.stav, tekst: s.tekst }));
  }
  const verzije = await verzijeOdredaba(db, [o.id]);
  const naDan = odredbaNaDan(o, verzije, new Map([[o.id, o.tekst], ...delovi.map((d): [string, string] => [d.id, d.tekst])]), datum, vazenje.tekst_vazi_od);
  if (naDan && vazenje.status !== "akt_nije_bio_na_snazi") {
    vazenje = { ...vazenje, ...obrazlozenjeNaDan(naDan, datum) };
    if (naDan.poznato && delovi.length) delovi = naDan.stavovi;
  }
  const lista = verzije.get(o.id) ?? [];
  const verzija = lista.length ? bezTeksta(verzijaNaDan(lista, datum).verzija ?? lista[0]) : null;
  return {
    citat: await citat(db, o),
    naslov_clana: o.naslov,
    glava: o.glava,
    tekst: vazenje.status === "akt_nije_bio_na_snazi" ? null : naDan?.poznato ? naDan.tekst : o.tekst,
    stavovi: delovi.length ? delovi : undefined,
    verzija,
    vazenje,
    napomena: NAPOMENA,
  };
}

/** Grupno čitanje do 15 odredbi u jednom pozivu (3 grupna D1 upita + zajedničko važenje po aktu). */
export async function procitajOdredbe(env: KorpusEnv, ulaz: { ids: string[]; datum?: string }) {
  const db = env.KORPUS;
  const datum = proveriDatum(ulaz.datum);
  const jedinstveni = [...new Set(ulaz.ids.map((x) => x.trim()).filter(Boolean))].slice(0, 15);
  if (!jedinstveni.length) throw new GreskaUpita("neispravan_unos", "Lista `ids` je prazna.");
  const idsJson = JSON.stringify(jedinstveni);

  const [odredbeRedovi, verzije] = await Promise.all([
    db.prepare("SELECT * FROM odredbe WHERE id IN (SELECT value FROM json_each(?1))").bind(idsJson).all<OdredbaRed>(),
    verzijeOdredaba(db, jedinstveni),
  ]);

  const poId = new Map(odredbeRedovi.results.map((o) => [o.id, o]));
  const clanIds = [...poId.values()].filter((o) => o.nivo === "clan").map((o) => o.id);
  const stavoviPoClanu = new Map<string, { id: string; stav: number | string | null; tekst: string }[]>();
  if (clanIds.length) {
    const st = (await db.prepare(
      "SELECT id, clan_id, stav, tekst FROM odredbe WHERE clan_id IN (SELECT value FROM json_each(?1)) AND nivo = 'stav' ORDER BY rb",
    ).bind(JSON.stringify(clanIds)).all<OdredbaRed>()).results;
    for (const s of st) {
      if (!stavoviPoClanu.has(s.clan_id)) stavoviPoClanu.set(s.clan_id, []);
      stavoviPoClanu.get(s.clan_id)!.push({ id: s.id, stav: s.stav, tekst: s.tekst });
    }
  }

  const vazenje: Record<string, Awaited<ReturnType<typeof vazenjeUkratko>>> = {};
  for (const aktId of new Set([...poId.values()].map((o) => o.akt_id))) {
    vazenje[aktId] = await vazenjeUkratko(db, aktId, datum);
  }

  const odredbe = await Promise.all(
    jedinstveni.map(async (id) => {
      const o = poId.get(id);
      if (!o) return { id, greska: "nije_pronadjeno" };
      const nijeNaSnazi = vazenje[o.akt_id]?.status === "akt_nije_bio_na_snazi";
      let delovi = o.nivo === "clan" ? (stavoviPoClanu.get(o.id) ?? []) : [];
      const naDan = nijeNaSnazi ? null
        : odredbaNaDan(o, verzije, new Map([[o.id, o.tekst], ...delovi.map((d): [string, string] => [d.id, d.tekst])]), datum,
          vazenje[o.akt_id]?.tekst_vazi_od ?? null);
      if (naDan?.poznato && delovi.length) delovi = naDan.stavovi;
      const lista = verzije.get(o.id) ?? [];
      const verzija = lista.length ? verzijaNaDan(lista, datum).verzija ?? lista[0] : null;
      return {
        citat: await citat(db, o),
        naslov_clana: o.naslov,
        tekst: nijeNaSnazi ? null : delovi.length ? undefined : naDan?.poznato ? naDan.tekst : o.tekst,
        stavovi: nijeNaSnazi || !delovi.length ? undefined : delovi,
        verzija: verzija ? bezTeksta(verzija) : null,
        // samo kad se odredba menjala od početka praćenja: tačnije od važenja po aktu
        vazenje: naDan ? obrazlozenjeNaDan(naDan, datum) : undefined,
      };
    }),
  );
  return { odredbe, vazenje_akata: vazenje, napomena: NAPOMENA };
}

export async function vaziLi(env: KorpusEnv, adresa: AdresaOdredbe & { datum?: string }) {
  const db = env.KORPUS;
  const datum = proveriDatum(adresa.datum);
  let o: OdredbaRed | null = null;
  let aktId: string;
  if (adresa.id || adresa.clan) {
    o = await odredba(db, await odrediId(db, adresa));
    aktId = o.akt_id;
  } else if (adresa.akt) {
    aktId = (await nadjiAkt(db, adresa.akt)).id;
  } else {
    throw new GreskaUpita("neispravan_unos", "Navedite odredbu (`id` ili `akt` + `clan`) ili samo `akt`.");
  }
  const { akti } = await aktiIGlasnici(db);
  const poAktu = await vazenjeAkta(db, aktId, datum);
  const naDan = o && poAktu.status !== "akt_nije_bio_na_snazi"
    ? odredbaNaDan(o, await verzijeOdredaba(db, [o.id]), new Map([[o.id, o.tekst]]), datum, poAktu.tekst_vazi_od) : null;
  return {
    akt: aktId,
    naziv_akta: akti.get(aktId)!.naziv,
    citat: o ? await citat(db, o) : undefined,
    ...poAktu,
    ...(naDan ? obrazlozenjeNaDan(naDan, datum) : {}),
    napomena: NAPOMENA,
  };
}

export async function istorija(env: KorpusEnv, adresa: AdresaOdredbe) {
  const db = env.KORPUS;
  let aktId: string;
  let o: OdredbaRed | null = null;
  if (adresa.id || adresa.clan) {
    o = await odredba(db, await odrediId(db, adresa));
    aktId = o.akt_id;
  } else if (adresa.akt) aktId = (await nadjiAkt(db, adresa.akt)).id;
  else throw new GreskaUpita("neispravan_unos", "Navedite `akt` ili odredbu.");
  const { akti, glasnici } = await aktiIGlasnici(db);
  const verzije = o
    ? (await db.prepare("SELECT v.verzija, v.vazi_od, v.vazi_od_tacno, v.vazi_do, v.tekst_hash, COALESCE(v.tekst, o.tekst) AS tekst " +
        "FROM verzije v JOIN odredbe o ON o.id = v.odredba_id WHERE v.odredba_id = ? ORDER BY v.vazi_od").bind(o.id).all()).results
    : undefined;
  return {
    akt: aktId,
    naziv_akta: akti.get(aktId)!.naziv,
    citat: o ? await citat(db, o) : undefined,
    objavljivanja: (glasnici.get(aktId) ?? []).map((g) => ({
      glasnik: g.broj,
      opis: g.opis,
      datum_objave: g.datum_objave,
      stupanje_na_snagu: g.stupanje_na_snagu,
      izvor_datuma: g.stupanje_izvor,
      odlozena_primena: g.primena_napomena ? { odredba: g.primena_odredba, tekst: g.primena_napomena } : undefined,
    })),
    verzije_odredbe: verzije,
    napomene: [
      "Raniji tekst odredbe je u korpusu samo za izmene posle početka praćenja Službenog glasnika (decembar 2026, od broja 121/2026).",
      "Za zakone je vazi_od određen po članu, iz oznaka PIS-a o tome koja izmena je menjala koji član; za ostale akte po poslednjoj izmeni akta.",
      "vazi_od_tacno = 0 znači da tekst važi najkasnije od navedenog datuma (možda i ranije, ako ga poslednja izmena nije menjala).",
    ],
    napomena: NAPOMENA,
  };
}

/** Razlika dve verzije teksta po rečima (LCS). */
export function razlikaPoRecima(a: string, b: string): { tip: "isto" | "obrisano" | "dodato"; tekst: string }[] {
  const x = a.split(/(\s+)/).filter(Boolean);
  const y = b.split(/(\s+)/).filter(Boolean);
  if (x.length * y.length > 4_000_000) return [{ tip: "obrisano", tekst: a }, { tip: "dodato", tekst: b }];
  const dp = Array.from({ length: x.length + 1 }, () => new Uint32Array(y.length + 1));
  for (let i = x.length - 1; i >= 0; i--)
    for (let j = y.length - 1; j >= 0; j--)
      dp[i][j] = x[i] === y[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
  const out: { tip: "isto" | "obrisano" | "dodato"; tekst: string }[] = [];
  const dodaj = (tip: "isto" | "obrisano" | "dodato", t: string) => {
    const zadnji = out.at(-1);
    if (zadnji && zadnji.tip === tip) zadnji.tekst += t;
    else out.push({ tip, tekst: t });
  };
  let i = 0, j = 0;
  while (i < x.length && j < y.length) {
    if (x[i] === y[j]) { dodaj("isto", x[i]); i++; j++; }
    else if (dp[i + 1][j] >= dp[i][j + 1]) dodaj("obrisano", x[i++]);
    else dodaj("dodato", y[j++]);
  }
  while (i < x.length) dodaj("obrisano", x[i++]);
  while (j < y.length) dodaj("dodato", y[j++]);
  return out;
}

export async function razlika(env: KorpusEnv, ulaz: { id: string; od: string; do: string }) {
  const db = env.KORPUS;
  const o = await odredba(db, ulaz.id);
  const q = db.prepare("SELECT v.verzija, COALESCE(v.tekst, o.tekst) AS tekst FROM verzije v JOIN odredbe o ON o.id = v.odredba_id WHERE v.odredba_id = ? AND v.verzija = ?");
  const [a, b] = await Promise.all([q.bind(o.id, ulaz.od).first<{ tekst: string }>(), q.bind(o.id, ulaz.do).first<{ tekst: string }>()]);
  if (!a || !b) {
    const dostupne = (await db.prepare("SELECT verzija FROM verzije WHERE odredba_id = ?").bind(o.id).all<{ verzija: string }>()).results.map((r) => r.verzija);
    throw new GreskaUpita("nije_pronadjeno", `Za ${o.id} dostupne su verzije: ${dostupne.join(", ") || "nijedna"}.`);
  }
  return { citat: await citat(db, o), od: ulaz.od, do: ulaz.do, razlika: razlikaPoRecima(a.tekst, b.tekst), napomena: NAPOMENA };
}

// D1 odbija LIKE/GLOB obrazac duži od 50 bajtova („LIKE or GLOB pattern too complex“), a ID-jevi
// akata su često duži (npr. zakon-o-poreskom-postupku-i-poreskoj-administraciji/). Zato se
// „počinje sa“ piše kao opseg: kolona >= 'x/' AND kolona < 'x0' ('0' je znak posle '/'),
// što uz to koristi indeks. Ne koristiti LIKE sa ID-jem u obrascu.
export function opsegPrefiksa(prefiks: string): [string, string] {
  const posle = prefiks.slice(0, -1) + String.fromCharCode(prefiks.charCodeAt(prefiks.length - 1) + 1);
  return [prefiks, posle];
}

export async function upucivanja(env: KorpusEnv, adresa: AdresaOdredbe & { smer?: "odlazna" | "dolazna" | "oba" }) {
  const db = env.KORPUS;
  const o = await odredba(db, await odrediId(db, adresa));
  const smer = adresa.smer ?? "oba";
  const [od, doP] = opsegPrefiksa(o.id + "/");
  type U = { izvor_id: string; cilj_id: string | null; cilj_akt: string | null; cilj_clan: string; cilj_stav: number | string | null; cilj_tacka: number | null; izraz: string; nacin: string };
  const odlazna = smer === "dolazna" ? [] : (await db
    .prepare("SELECT * FROM upucivanja WHERE izvor_id = ?1 OR (izvor_id >= ?2 AND izvor_id < ?3) LIMIT 200")
    .bind(o.id, od, doP).all<U>()).results;
  const [clanAkt, clanBroj] = [o.akt_id, o.clan];
  const ceoClan = o.nivo === "clan" && !o.samostalni_glasnik;
  const dolazna = smer === "odlazna" ? [] : (await db
    .prepare(
      "SELECT * FROM upucivanja WHERE cilj_id = ?1 OR (cilj_id >= ?2 AND cilj_id < ?3)" +
      (ceoClan ? " OR (cilj_akt = ?4 AND cilj_clan = ?5 AND cilj_id IS NULL)" : "") +
      " LIMIT 200",
    )
    .bind(...(ceoClan ? [o.id, od, doP, clanAkt, clanBroj] : [o.id, od, doP])).all<U>()).results;
  const opis = async (id: string | null) => {
    if (!id) return null;
    const r = await db.prepare("SELECT * FROM odredbe WHERE id = ?").bind(id).first<OdredbaRed>();
    return r ? (await citat(db, r)).oznaka : null;
  };
  const sredi = async (u: U) => ({
    izvor: { id: u.izvor_id, oznaka: await opis(u.izvor_id) },
    cilj: { id: u.cilj_id, oznaka: await opis(u.cilj_id), akt: u.cilj_akt, clan: u.cilj_clan, stav: u.cilj_stav, tacka: u.cilj_tacka },
    izraz: u.izraz,
    nacin: u.nacin,
  });
  return {
    citat: await citat(db, o),
    odlazna: await Promise.all(odlazna.map(sredi)),
    dolazna: await Promise.all(dolazna.map(sredi)),
    napomene: [
      "Upućivanja su izvučena iz teksta pravilima (regex). nacin: izricito = akt je naveden u tekstu; pretpostavljeno = isti akt jer drugi nije naveden; spoljni = akt nije u korpusu.",
    ],
    napomena: NAPOMENA,
  };
}

// --------------------------------------------------------------------------- upućivanja: izvodi

export interface IzvodiUlaz extends AdresaOdredbe {
  /** samo rečenice sa „shodno“ */
  samo_shodno?: boolean;
  /** deo naziva cilja, npr. „parnični“ */
  cilj?: string;
  /** najviše izvoda (podrazumevano 60) */
  limit?: number;
}

function kratkaOznaka(o: Pick<OdredbaRed, "id" | "clan" | "stav" | "tacka" | "samostalni_glasnik">): string {
  let s = o.samostalni_glasnik ? `sam. čl. ${o.clan} (izm. ${o.samostalni_glasnik})` : jedinicaOdredbe(o).replace("član ", "čl. ").replace(/\.$/, "");
  s += oznakaPonavljanja(o.id);
  if (o.stav) s += ` st. ${o.stav}`;
  if (o.tacka) s += ` tač. ${o.tacka}`;
  return s;
}

/**
 * Optimizovana putanja za pitanja „na koje druge propise upućuje akt (ili član)“: umesto punih tekstova
 * vraća kratke izvode (rečenicu sa upućivanjem) grupisane po cilju, uz tačnu oznaku člana i stava i
 * verziju teksta akta. Obuhvata i opšta upućivanja bez broja člana („zakon kojim se uređuje …“), koja
 * graf `upucivanja` nema, i upućivanja sa brojem člana na druge akte iz grafa.
 */
export async function upucivanjaIzvodi(env: KorpusEnv, ulaz: IzvodiUlaz) {
  const db = env.KORPUS;
  if (!ulaz.akt && !ulaz.id) throw new GreskaUpita("neispravan_unos", "Navedite `akt` (ceo akt) ili `id` / `akt`+`clan` (jedan član ili stav).");
  let akt: AktRed;
  let prefiks: string | undefined;
  if (ulaz.id || ulaz.clan) {
    prefiks = await odrediId(db, ulaz);
    akt = await nadjiAkt(db, prefiks.split("/")[0]);
  } else {
    akt = await nadjiAkt(db, ulaz.akt!);
  }
  const limit = Math.min(Math.max(ulaz.limit ?? 60, 1), 200);
  // stav nosi i tekst svojih tačaka; tačka kao adresa: njen stav
  const stavPrefiks = prefiks?.replace(/\/t-\d+$/, "");
  const [od, doP] = stavPrefiks ? opsegPrefiksa(stavPrefiks + "/") : ["", ""];
  const redovi = (await sPonavljanjem(() => db
    .prepare(
      "SELECT id, akt_id, clan, stav, tacka, samostalni_glasnik, tekst FROM odredbe WHERE akt_id = ?1 AND nivo = 'stav'" +
      (stavPrefiks ? " AND (id = ?2 OR (id >= ?3 AND id < ?4))" : "") +
      // grubo predfiltriranje; tačno izdvajanje radi izvuciIzvode
      " AND (instr(tekst, 'akon') > 0 OR instr(tekst, 'ropis') > 0 OR instr(tekst, 'redb') > 0 OR instr(tekst, 'ravilnik') > 0)" +
      " ORDER BY rb",
    )
    .bind(...(stavPrefiks ? [akt.id, stavPrefiks, od, doP] : [akt.id]))
    .all<OdredbaRed>())).results;

  const filterCilj = ulaz.cilj ? normalizuj(ulaz.cilj) : undefined;
  type Stavka = { id: string; oznaka: string; izvod: string; shodno: boolean };
  const grupe = new Map<string, { cilj: string; shodno: boolean; odredbe: Stavka[] }>();
  let ukupno = 0;
  let odseceno = false;
  for (const r of redovi) {
    for (const iz of izvuciIzvode(r.tekst, akt.naziv)) {
      if (ulaz.samo_shodno && !iz.shodno) continue;
      if (filterCilj && !normalizuj(iz.cilj).includes(filterCilj)) continue;
      if (ukupno >= limit) { odseceno = true; continue; }
      ukupno++;
      const g = grupe.get(iz.cilj) ?? { cilj: iz.cilj, shodno: false, odredbe: [] };
      g.shodno ||= iz.shodno;
      g.odredbe.push({ id: r.id, oznaka: kratkaOznaka(r), izvod: iz.izvod, shodno: iz.shodno });
      grupe.set(iz.cilj, g);
    }
  }

  // upućivanja sa brojem člana na druge akte (graf); samo kratko, bez teksta
  const [gOd, gDo] = opsegPrefiksa((stavPrefiks ?? akt.id) + "/");
  const graf = ulaz.samo_shodno ? [] : (await sPonavljanjem(() => db
    .prepare(
      "SELECT izvor_id, cilj_akt, cilj_clan, cilj_stav, cilj_tacka, cilj_id, izraz, nacin FROM upucivanja " +
      "WHERE (izvor_id = ?1 OR (izvor_id >= ?2 AND izvor_id < ?3)) AND nacin IN ('izricito', 'spoljni') AND (cilj_akt IS NULL OR cilj_akt != ?4) LIMIT 100",
    )
    .bind(stavPrefiks ?? akt.id, gOd, gDo, akt.id)
    .all<{ izvor_id: string; cilj_akt: string | null; cilj_clan: string; cilj_stav: number | string | null; cilj_tacka: number | null; cilj_id: string | null; izraz: string; nacin: string }>()))
    .results.filter((u) => !filterCilj || normalizuj(u.izraz).includes(filterCilj));

  // „zakon o X“ koji je u korpusu: dodaj id akta da se može odmah čitati
  const { akti, glasnici } = await aktiIGlasnici(db);
  // graf je pravilima razrešio naziv u akt; zadrži samo gde se naziv tog akta zaista vidi u izrazu
  // (npr. „Carinski zakon“ ne sme da se poklopi sa svakim „Zakona …“)
  const grafProveren = graf.map((u) => {
    if (!u.cilj_akt) return u;
    const a = akti.get(u.cilj_akt);
    const potvrdjen = !!a && normalizuj(u.izraz).includes(normalizuj(a.naziv).replace(/^zakon /, "").trim() || "\u0000");
    return potvrdjen ? u : { ...u, cilj_akt: null, cilj_id: null };
  });
  const poNazivu = new Map([...akti.values()].map((a) => [normalizuj(a.naziv), a.id]));
  const sortirane = [...grupe.values()].sort((a, b) => Number(b.shodno) - Number(a.shodno) || b.odredbe.length - a.odredbe.length);
  return {
    akt: {
      id: akt.id,
      naziv: akt.naziv,
      glasnik: glasnikOznaka(glasnici.get(akt.id) ?? []),
      verzija_teksta: `${akt.vrsta_teksta ?? "tekst"} zaključno sa br. ${akt.verzija}`,
      pis_url: akt.pis_url,
    },
    obuhvat: stavPrefiks ?? "ceo akt",
    ukupno_izvoda: ukupno,
    odseceno,
    upucivanja: sortirane.map((g) => ({ ...g, cilj_akt: poNazivu.get(normalizuj(g.cilj)) ?? null })),
    sa_brojem_clana: grafProveren.map((u) => ({
      izvor: u.izvor_id,
      izraz: u.izraz,
      cilj_akt: u.cilj_akt,
      cilj: u.cilj_id ?? [u.cilj_clan && `čl. ${u.cilj_clan}`, u.cilj_stav && `st. ${u.cilj_stav}`].filter(Boolean).join(" "),
    })),
    napomene: [
      "Izvodi su rečenice sa upućivanjem, izdvojene pravilima iz teksta stava; ceo tekst daje procitaj_odredbu({ ids }).",
      "Obuhvaćeno: „zakon/propis/uredba/pravilnik kojim se uređuje …“ i „Zakon o …“. Nisu obuhvaćena upućivanja bez reči zakon/propis (npr. „prema pravilima upravnog postupka“) ni „u skladu sa zakonom“ bez naziva.",
    ],
    napomena: NAPOMENA,
  };
}

export async function pojmovnik(env: KorpusEnv, ulaz: { pojam: string; akt?: string }) {
  const db = env.KORPUS;
  const n = normalizuj(ulaz.pojam);
  if (!n) throw new GreskaUpita("neispravan_unos", "Pojam je prazan.");
  const aktId = ulaz.akt ? (await nadjiAkt(db, ulaz.akt)).id : undefined;
  const redovi = (await db
    .prepare(
      "SELECT p.pojam, p.definicija, p.vrsta, o.* FROM pojmovi p JOIN odredbe o ON o.id = p.odredba_id " +
      // instr umesto LIKE '%…%': D1 odbija LIKE obrazac duži od 50 bajtova
      "WHERE (p.pojam_norm = ?1 OR instr(p.pojam_norm, ?2) > 0)" + (aktId ? " AND o.akt_id = ?3" : "") +
      " ORDER BY (p.pojam_norm = ?1) DESC, o.akt_id LIMIT 30",
    )
    .bind(...(aktId ? [n, n, aktId] : [n, n]))
    .all<OdredbaRed & { pojam: string; definicija: string; vrsta: string }>()).results;
  return {
    pojam: ulaz.pojam,
    pogoci: await Promise.all(redovi.map(async (r) => ({ pojam: r.pojam, vrsta: r.vrsta, definicija: r.definicija, citat: await citat(db, r) }))),
    napomena: NAPOMENA,
  };
}

export async function kolizije(env: KorpusEnv, ulaz: AdresaOdredbe & { status?: string; izvor?: "osnovno" | "lean" | "llm" | "heuristika" | "svi" }) {
  const db = env.KORPUS;
  let filterId: string | undefined;
  let aktId: string | undefined;
  if (ulaz.id || ulaz.clan) filterId = await odrediId(db, ulaz);
  else if (ulaz.akt) aktId = (await nadjiAkt(db, ulaz.akt)).id;
  const uslovi: string[] = [];
  const vez: unknown[] = [];
  if (filterId) { uslovi.push("n.id IN (SELECT nalaz_id FROM nalazi_odredbe WHERE odredba_id = ? OR (odredba_id >= ? AND odredba_id < ?))"); vez.push(filterId, ...opsegPrefiksa(filterId + "/")); }
  if (aktId) { uslovi.push("n.id IN (SELECT nalaz_id FROM nalazi_odredbe WHERE odredba_id >= ? AND odredba_id < ?)"); vez.push(...opsegPrefiksa(aktId + "/")); }
  if (ulaz.status) { uslovi.push("n.status = ?"); vez.push(ulaz.status); }
  if (ulaz.izvor === "osnovno") uslovi.push("(n.izvor = 'lean' OR n.status = 'llmKolizija')");
  else if (ulaz.izvor && ulaz.izvor !== "svi") { uslovi.push("n.izvor = ?"); vez.push(ulaz.izvor); }
  // Jedan odlazak u D1 (batch od tri upita sa istim uslovima). Ranije je bilo 1 + N + 2M
  // upita (po nalazu i po odredbi): ceo korpus ~200 upita i ~11 s, a sa više nalaza
  // i preko limita upita po pozivu Workera.
  const gde = uslovi.length ? " WHERE " + uslovi.join(" AND ") : "";
  const izNalaza = `FROM nalazi_odredbe x JOIN nalazi n ON n.id = x.nalaz_id${gde}`;
  const [nalazi, veze, redovi] = await sPonavljanjem(async () => {
    const [n, v, r] = await db.batch([
      db.prepare(`SELECT * FROM nalazi n${gde} ORDER BY n.izvor, n.id`).bind(...vez),
      db.prepare(`SELECT x.* ${izNalaza} ORDER BY x.rowid`).bind(...vez),
      db.prepare(`SELECT * FROM odredbe WHERE id IN (SELECT x.odredba_id ${izNalaza})`).bind(...vez),
    ]);
    return [
      n.results as { id: string; izvor: string; status: string; vrsta: string; tema: string | null; oblast: string | null; opis: string; dokaz: string | null; dokaz_url: string | null }[],
      v.results as { nalaz_id: string; odredba_id: string; uloga: string; verzija: string; tekst_hash: string | null; tekst_hash_aktuelan: number | null }[],
      r.results as OdredbaRed[],
    ] as const;
  });
  const poId = new Map(redovi.map((r) => [r.id, r]));
  const poNalazu = new Map<string, typeof veze>();
  for (const x of veze) {
    if (!poNalazu.has(x.nalaz_id)) poNalazu.set(x.nalaz_id, []);
    poNalazu.get(x.nalaz_id)!.push(x);
  }
  const out = await Promise.all(nalazi.map(async (n) => ({
    ...n,
    odredbe: await Promise.all((poNalazu.get(n.id) ?? []).map(async (x) => {
      const r = poId.get(x.odredba_id);
      return {
        uloga: x.uloga,
        citat: r ? await citat(db, r) : { id: x.odredba_id },
        verzija_u_nalazu: x.verzija,
        tekst_nepromenjen: x.tekst_hash_aktuelan === null ? null : x.tekst_hash_aktuelan === 1,
      };
    })),
  })));
  return {
    nalazi: out,
    statusi: {
      saglasno: "Lean je dokazao da je niža norma saglasna višoj",
      razlikaDopustena: "Lean je dokazao razliku; pravna ocena: dopuštena",
      kandidatZaOcenu: "Lean je dokazao razliku; potrebna pravna ocena",
      kolizija: "potvrđena kolizija",
      anomalija: "formalno dokazana anomalija unutar propisa",
      pravnaPraznina: "formalno dokazana pravna praznina",
      llmKolizija: "LLM ocena: verovatna kolizija (nije dokaz ni pravno mišljenje); opis navodi pravilo koje je rešava",
      llmRazlika: "LLM ocena: razlika koju razrešava pravilo kolizije (lex superior / specialis / posterior, izuzetak)",
      llmZastarela: "tekst odredbe se promenio posle LLM ocene; ocena čeka obnovu",
      kandidat: "heuristički kandidat (korak 1), nije formalno proveren",
    },
    napomena: NAPOMENA,
  };
}

export async function proveriFormalno(env: KorpusEnv, adresa: AdresaOdredbe) {
  const db = env.KORPUS;
  let o: OdredbaRed | null = null;
  let akt: AktRed | null = null;
  let prefiks: string;
  if (adresa.id || adresa.clan) {
    o = await odredba(db, await odrediId(db, adresa));
    prefiks = o.id + "/";
  } else if (adresa.akt) {
    akt = await nadjiAkt(db, adresa.akt);
    prefiks = akt.id + "/";
  } else {
    throw new GreskaUpita("neispravan_unos", "Navedite odredbu (`id` ili `akt` + `clan`) ili `akt`.");
  }
  const exactId = o ? o.id : akt!.id;
  const reference = (await db
    .prepare("SELECT * FROM lean_reference WHERE odredba_id = ? OR (odredba_id >= ? AND odredba_id < ?) ORDER BY odredba_id, lokacija")
    .bind(exactId, ...opsegPrefiksa(prefiks)).all<{ odredba_id: string; lokacija: string; url: string; verzija: string; tekst_hash: string | null; tekst_hash_aktuelan: number | null }>()).results;
  const nalazi = (await db
    .prepare("SELECT DISTINCT n.* FROM nalazi n JOIN nalazi_odredbe x ON x.nalaz_id = n.id WHERE n.izvor = 'lean' AND (x.odredba_id = ? OR (x.odredba_id >= ? AND x.odredba_id < ?)) ORDER BY n.id")
    .bind(exactId, ...opsegPrefiksa(prefiks)).all<{ id: string; status: string; opis: string; dokaz: string; dokaz_url: string }>()).results;
  const zastarelo = reference.some((r) => r.tekst_hash_aktuelan === 0);
  const predmet = o ? "Odredba" : "Akt";
  return {
    citat: o ? await citat(db, o) : undefined,
    akt: akt?.id,
    naziv_akta: akt?.naziv,
    formalizovano: reference.length > 0,
    lean_reference: reference.map((r) => ({
      odredba: r.odredba_id,
      lokacija: r.lokacija,
      url: r.url,
      verzija: r.verzija,
      tekst_nepromenjen: r.tekst_hash_aktuelan === null ? null : r.tekst_hash_aktuelan === 1,
    })),
    dokazani_nalazi: nalazi.map((n) => ({ id: n.id, status: n.status, opis: n.opis, teorema: n.dokaz, url: n.dokaz_url })),
    zakljucak: reference.length === 0
      ? `${predmet} još nije formalizovan u Lean-u.`
      : zastarelo
        ? "Formalizacija postoji, ali je vezana za tekst koji se od tada promenio: dokaz se odnosi na raniju verziju."
        : "Formalizacija postoji i vezana je za tekst identičan tekstu u korpusu. Teoreme proverava CI (lake build) pri svakoj izmeni repozitorijuma; server ne pokreće Lean.",
    napomena: NAPOMENA,
  };
}
