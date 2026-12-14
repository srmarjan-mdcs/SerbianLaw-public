// Ista pravila kao skripte/normalizacija.py (test: test/normalizacija.json).

const CIR_LAT: Record<string, string> = {
  а: "a", б: "b", в: "v", г: "g", д: "d", ђ: "đ", е: "e", ж: "ž", з: "z", и: "i",
  ј: "j", к: "k", л: "l", љ: "lj", м: "m", н: "n", њ: "nj", о: "o", п: "p", р: "r",
  с: "s", т: "t", ћ: "ć", у: "u", ф: "f", х: "h", ц: "c", ч: "č", џ: "dž", ш: "š",
};
const BEZ_DIJAKRITIKA: Record<string, string> = { đ: "dj", č: "c", ć: "c", š: "s", ž: "z" };

export function uLatinicu(tekst: string): string {
  let out = "";
  for (const ch of tekst.toLowerCase()) out += CIR_LAT[ch] ?? ch;
  return out;
}

export function normalizuj(tekst: string): string {
  let s = uLatinicu(tekst.normalize("NFC"));
  let t = "";
  for (const ch of s) t += BEZ_DIJAKRITIKA[ch] ?? ch;
  s = t.normalize("NFD").replace(/[̀-ͯ]/g, "");
  return s.replace(/[^0-9a-z]+/g, " ").trim().replace(/\s+/g, " ");
}

import SINONIMI from "../podaci/sinonimi.json";

interface GrupaSinonima { koreni: string[]; izrazi: string[]; akti?: string[] }
const GRUPE: GrupaSinonima[] = SINONIMI.grupe;
const ZANEMARI = new Set<string>(SINONIMI.zanemari_u_i_upitu);

/** Zamenski izrazi za normalizovanu reč upita (podaci/sinonimi.json), npr.
 * „potpisa“ → „izjave birača“. Grupa sa `akti` važi samo za pretragu bez
 * filtera akta ili sa jednim od tih akata. */
export function sinonimiReci(rec: string, aktId?: string): string[] {
  return GRUPE.filter((g) => (!aktId || !g.akti || g.akti.includes(aktId)) && g.koreni.some((k) => rec.startsWith(k)))
    .flatMap((g) => g.izrazi);
}

/** Akti na koje se odnosi grupa sinonima pokrenuta upitom (npr. „potpis“ → izborni zakoni).
 * Pogodak iz tih akata je verovatniji odgovor nego slučajno poklapanje reči u drugom propisu. */
export function aktiSinonima(upit: string): Set<string> {
  const reci = normalizuj(upit).split(" ");
  return new Set(GRUPE.filter((g) => g.akti && reci.some((r) => g.koreni.some((k) => r.startsWith(k))))
    .flatMap((g) => g.akti!));
}

/** Svi zamenski izrazi za upit, prirodnim tekstom (za embedding upita i izbor tačke). */
export function sinonimiUpita(upit: string, aktId?: string): string[] {
  return [...new Set(normalizuj(upit).split(" ").flatMap((r) => sinonimiReci(r, aktId)))];
}

function fraza(r: string): string {
  if (/^\d+$/.test(r)) return `"${r}"`;
  if (r.length >= 5) return `"${r.slice(0, Math.max(4, r.length - 2))}"*`;
  return `"${r}"`;
}

/** FTS5 upit: reči normalizovane, duže reči kao prefiks (gruba zamena za
 * srpske padeže: „skupštine“ → „skupsti*“). Reč sa sinonimom postaje
 * („reč“ ILI svi delovi izraza). Izostavljaju se upitne i
 * pomoćne reči („koliko“, „broj“, „za“…) ako ostane bar jedna druga. */
export function ftsUpit(upit: string, operator: "AND" | "OR" = "AND", aktId?: string): string | null {
  let reci = normalizuj(upit).split(" ").filter((r) => r.length > 1);
  if (reci.length === 0) return null;
  const bitne = reci.filter((r) => !ZANEMARI.has(r));
  if (bitne.length) reci = bitne;
  const delovi = reci.slice(0, 12).map((r) => {
    const izrazi = sinonimiReci(r, aktId);
    if (!izrazi.length) return fraza(r);
    const alt = izrazi.map((iz) => {
      const d = normalizuj(iz).split(" ").filter((x) => x.length > 1 && !ZANEMARI.has(x)).map(fraza);
      return d.length > 1 ? `(${d.join(" AND ")})` : d[0];
    });
    return `(${[fraza(r), ...alt].join(" OR ")})`;
  });
  return delovi.join(` ${operator} `);
}
