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

/** FTS5 upit: reči normalizovane, duže reči kao prefiks (gruba zamena za
 * srpske padeže: „skupštine“ → „skupsti*“). */
export function ftsUpit(upit: string, operator: "AND" | "OR" = "AND"): string | null {
  const reci = normalizuj(upit).split(" ").filter((r) => r.length > 1);
  if (reci.length === 0) return null;
  const delovi = reci.slice(0, 12).map((r) => {
    if (/^\d+$/.test(r)) return `"${r}"`;
    if (r.length >= 5) return `"${r.slice(0, Math.max(4, r.length - 2))}"*`;
    return `"${r}"`;
  });
  return delovi.join(` ${operator} `);
}
