#!/usr/bin/env node
// Pravi novi API ključ. Ključ se ispisuje JEDNOM; u bazu ide samo SHA-256.
// Upotreba: node skripte/novi_kljuc.mjs <id> [dnevni_limit] [opis]
import { createHash, randomBytes } from "node:crypto";

const [id, limit = "1000", ...opis] = process.argv.slice(2);
if (!id || !/^[a-z0-9-]{3,40}$/.test(id)) {
  console.error("Upotreba: node skripte/novi_kljuc.mjs <id: mala slova, cifre, crtice> [dnevni_limit] [opis]");
  process.exit(1);
}
const lim = Number(limit);
if (!Number.isInteger(lim) || lim <= 0) {
  console.error(`dnevni_limit mora biti pozitivan ceo broj, a ne „${limit}“.`);
  process.exit(1);
}
const kljuc = "slk_" + randomBytes(24).toString("base64url");
const hash = createHash("sha256").update(kljuc).digest("hex");
const q = (s) => "'" + String(s).replace(/'/g, "''") + "'";
const sql = `INSERT INTO kljucevi (id, hash, opis, dnevni_limit) VALUES (${q(id)}, ${q(hash)}, ${q(opis.join(" ") || id)}, ${lim});`;
console.log(`Ključ (sačuvajte ga, ne prikazuje se ponovo):\n  ${kljuc}\n`);
console.log("Upis u bazu (produkcija):");
console.log(`  npx wrangler d1 execute serbianlaw-pristup --remote --command "${sql}"`);
console.log("Lokalno:");
console.log(`  npx wrangler d1 execute serbianlaw-pristup --env lokalno --local --command "${sql}"`);
