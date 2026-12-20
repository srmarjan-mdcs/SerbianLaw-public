// Izvodi upućivanja na druge propise iz teksta stava (bez D1, da bi se testiralo jedinično).
// Graf `upucivanja` hvata samo upućivanja sa brojem člana („član 39. Zakona o …“). Opšta upućivanja
// („shodno se primenjuje zakon kojim se uređuje parnični postupak“) nemaju broj člana, pa ih ovde
// izvlačimo iz teksta i vraćamo kratak izvod umesto celog stava.

export interface Izvod {
  /** normalizovan naziv cilja, npr. „zakon kojim se uređuje parnični postupak“ */
  cilj: string;
  /** izraz tačno kako stoji u tekstu */
  izraz: string;
  /** rečenica u kojoj je upućivanje (skraćena oko izraza) */
  izvod: string;
  /** rečenica sadrži „shodno“ / „shodnom primenom“ */
  shodno: boolean;
}

const VELIKA = "A-ZČĆŠĐŽ";
// glava fraze: zakon / propis / uredba / pravilnik u bilo kom padežu, pa „kojim se uređuje …“ ili „o …“
const REF_RE = new RegExp(
  String.raw`\b(?<glava>[Zz]akon(?:a|om|u|i|ima|e)?|[Pp]ropis(?:a|i|ima|e|om)?|[Uu]redb(?:a|e|i|om|u)|[Pp]ravilnik(?:a|om|u)?)` +
    String.raw`\s+(?<uvod>(?:kojim|kojima|kojom|koji(?:ma)?)\s+se\s+(?:uređuj|uredi|propisuj|utvrđuj)\p{L}*\s+|o\s+)(?<predmet>[^,.;:()\n]{3,100})`,
  "gu",
);
// gde se rep fraze završava iako nema interpunkcije
// (primenjuje se na predmet fraze, posle „kojim se uređuje“ / „o“)
const KRAJ_RE = /\s+(?:i|ili)\s+(?:odredb|ovog|ovim|drug|propis|akt|primen|pravil|upisan)|\s+(?:ako|osim|kao i|u skladu|u roku|na osnovu|pod uslovom|odnosno|kad|kada|dok|shodno|se|primenjuj\p{L}*|važ\p{L}*|nije|nisu|ne|može|mogu|mora|moraju|sprovodi)(?=\s|$)/u;
const GLAVA_NORM: [RegExp, string][] = [
  [/^zakon/u, "zakon"],
  [/^propis/u, "propisi"],
  [/^uredb/u, "uredba"],
  [/^pravilnik/u, "pravilnik"],
];
const MAKS_IZVOD = 280;

function normalizujCilj(glava: string, rep: string): string {
  const g = glava.toLowerCase();
  const naziv = GLAVA_NORM.find(([re]) => re.test(g))?.[1] ?? g;
  const glagol: Record<string, string> = { uređuj: "uređuje", uredi: "uređuje", propisuj: "propisuje", utvrđuj: "utvrđuje" };
  const r = rep
    .toLowerCase()
    .replace(/^koji\p{L}*\s+se\s+(uređuj|uredi|propisuj|utvrđuj)\p{L}*/u, (_, gl: string) => `kojim se ${glagol[gl]}`)
    .replace(/\s+/gu, " ")
    .trim();
  return `${naziv} ${r}`;
}

function recenice(tekst: string): string[] {
  return tekst
    .split(new RegExp(String.raw`\n+|(?<=[.;:])\s+(?=[${VELIKA}0-9„(])`, "u"))
    .map((s) => s.trim())
    .filter(Boolean);
}

function skrati(recenica: string, izraz: string): string {
  if (recenica.length <= MAKS_IZVOD) return recenica;
  const i = Math.max(0, recenica.indexOf(izraz));
  const start = Math.max(0, Math.min(i - 100, recenica.length - MAKS_IZVOD));
  return (start > 0 ? "…" : "") + recenica.slice(start, start + MAKS_IZVOD).trim() + (start + MAKS_IZVOD < recenica.length ? "…" : "");
}

// „odredbe ovog zakona o …“, „ovim zakonom kojim se …“: upućivanje na isti akt
const ISTI_AKT_RE = /\b(?:ovog|ovim|ovaj|ovom|ovoga|ove|ova)\s+$/iu;

/** Sva upućivanja na druge propise u tekstu stava, jedno po (cilj, rečenica).
 *  `nazivAkta` (npr. „Zakon o izvršenju i obezbeđenju“) izostavlja upućivanja akta na samog sebe. */
export function izvuciIzvode(tekst: string, nazivAkta?: string): Izvod[] {
  const sam = nazivAkta ? nazivAkta.toLowerCase().replace(/\s+/gu, " ").trim() : undefined;
  const out: Izvod[] = [];
  const vidjeno = new Set<string>();
  for (const rec of recenice(tekst)) {
    for (const m of rec.matchAll(REF_RE)) {
      if (ISTI_AKT_RE.test(rec.slice(Math.max(0, m.index! - 12), m.index!))) continue;
      let predmet = m.groups!.predmet;
      const k = predmet.match(KRAJ_RE);
      if (k?.index !== undefined) predmet = predmet.slice(0, k.index);
      // bez interpunkcije rep ume da pređe u ostatak rečenice: naziv predmeta je retko duži od 8 reči
      predmet = predmet.trim().split(/\s+/u).slice(0, 8).join(" ");
      if (predmet.length < 3 || /^(?:izmenama|dopunama|izmenama i dopunama)$/u.test(predmet)) continue;
      const rep = `${m.groups!.uvod.trim()} ${predmet}`;
      const izraz = `${m.groups!.glava} ${rep}`;
      const cilj = normalizujCilj(m.groups!.glava, rep);
      if (sam && cilj === sam) continue;
      const kljuc = cilj + "\u0000" + rec;
      if (vidjeno.has(kljuc)) continue;
      vidjeno.add(kljuc);
      out.push({ cilj, izraz, izvod: skrati(rec, izraz), shodno: /shodn/iu.test(rec) });
    }
  }
  return out;
}
