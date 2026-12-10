#!/usr/bin/env node
// Ocena kvaliteta pretrage na srpskom nad pokrenutim serverom:
// recall@10 i MRR za režime tekst / semanticki / hibrid.
//   SERBIANLAW_URL=https://serbianlaw-mcp.lawgika.workers.dev API_KLJUC=slk_... node skripte/oceni_pretragu.mjs
import { readFileSync } from "node:fs";

const BASE = process.env.SERBIANLAW_URL ?? "http://localhost:8787";
const KLJUC = process.env.API_KLJUC;
if (!KLJUC) { console.error("Postavite API_KLJUC."); process.exit(1); }
const { upiti } = JSON.parse(readFileSync(new URL("../test/zlatni_upiti.json", import.meta.url), "utf8"));

for (const rezim of ["tekst", "semanticki", "hibrid"]) {
  let pogodaka = 0, mrr = 0, napomene = new Set();
  const promasaji = [];
  for (const u of upiti) {
    const r = await fetch(`${BASE}/api/v1/pretraga?q=${encodeURIComponent(u.upit)}&rezim=${rezim}&limit=10`, {
      headers: { authorization: `Bearer ${KLJUC}` },
    });
    const j = await r.json();
    (j.napomene ?? []).forEach((n) => napomene.add(n));
    const ids = (j.rezultati ?? []).map((x) => x.citat.id);
    const poz = Math.min(...u.ocekivano.map((e) => ids.indexOf(e)).filter((i) => i >= 0));
    if (Number.isFinite(poz)) { pogodaka++; mrr += 1 / (poz + 1); } else promasaji.push(u.upit);
  }
  console.log(`${rezim.padEnd(11)} recall@10 = ${pogodaka}/${upiti.length}   MRR = ${(mrr / upiti.length).toFixed(3)}`);
  if (promasaji.length) console.log("  promašaji:", promasaji.join(" | "));
  for (const n of napomene) console.log("  napomena:", n);
}
