import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { ftsUpit, normalizuj } from "../src/normalizacija";
import { razlikaPoRecima } from "../src/upiti";

describe("normalizacija (isti primeri kao skripte/normalizacija.py)", () => {
  const primeri: [string, string][] = JSON.parse(readFileSync(new URL("./normalizacija.json", import.meta.url), "utf8"));
  for (const [ulaz, izlaz] of primeri) it(ulaz, () => expect(normalizuj(ulaz)).toBe(izlaz));
});

describe("FTS upit", () => {
  it("ćirilica i latinica daju isti upit", () => {
    expect(ftsUpit("изборно право")).toBe(ftsUpit("izborno pravo"));
  });
  it("duže reči postaju prefiks, brojevi ostaju tačni", () => {
    expect(ftsUpit("skupštine 250")).toBe('"skupsti"* AND "250"');
  });
  it("prazan upit", () => expect(ftsUpit(" ,. ")).toBeNull());
  it("navodnici i operatori iz upita ne prolaze u FTS sintaksu", () => {
    expect(ftsUpit('"NEAR( OR *')).toBe('"near" AND "or"');
  });
});

describe("razlika po rečima", () => {
  it("označava obrisano i dodato", () => {
    const r = razlikaPoRecima("rok od 30 dana", "rok od 45 dana");
    expect(r.filter((d) => d.tip !== "isto").map((d) => d.tekst)).toEqual(["30", "45"]);
  });
});

import { hammingKandidati, lazniVektor, uBinarno, type VektorskiIndeks } from "../src/vektori";

describe("vektori (isti format kao skripte/vektori_zajednicko.py)", () => {
  const primeri: { tekst: string; prvih8: number[]; binarno16: number[] }[] = JSON.parse(
    readFileSync(new URL("./vektori.json", import.meta.url), "utf8"),
  );
  for (const p of primeri) {
    it(`test vektor: ${p.tekst}`, () => {
      const v = lazniVektor(p.tekst);
      p.prvih8.forEach((x, i) => expect(v[i]).toBeCloseTo(x, 5));
      expect([...new Uint8Array(uBinarno(v).buffer).slice(0, 16)]).toEqual(p.binarno16);
    });
  }
  it("Hamming nalazi isti vektor i poštuje filter akta", () => {
    const tekstovi = Array.from({ length: 500 }, (_, i) => `stav ${i}`);
    const vektori = tekstovi.map(lazniVektor);
    const bitovi = new Uint32Array(vektori.length * 32);
    vektori.forEach((v, i) => bitovi.set(uBinarno(v), i * 32));
    const akti = Uint16Array.from(tekstovi, (_, i) => i % 2);
    const ix: VektorskiIndeks = { izgradjeno: "x", model: null, broj: vektori.length, bitovi, akti, aktiImena: ["a", "b"] };
    expect(hammingKandidati(ix, vektori[123], 5)[0]).toBe(123);
    expect(hammingKandidati(ix, vektori[123], 5, 0).every((i) => i % 2 === 0)).toBe(true);
  });
  it("filter akta kad akt ima manje vektora od traženog broja kandidata", () => {
    const vektori = Array.from({ length: 400 }, (_, i) => lazniVektor(`v ${i}`));
    const bitovi = new Uint32Array(vektori.length * 32);
    vektori.forEach((v, i) => bitovi.set(uBinarno(v), i * 32));
    const akti = Uint16Array.from(vektori, (_, i) => (i < 50 ? 1 : 0)); // akt 1: 50 vektora
    const ix: VektorskiIndeks = { izgradjeno: "x", model: null, broj: vektori.length, bitovi, akti, aktiImena: ["a", "b"] };
    const k = hammingKandidati(ix, vektori[10], 300, 1);
    expect(k.length).toBe(50);
    expect(k.every((i) => i < 50)).toBe(true);
    expect(k[0]).toBe(10);
  });
  it("tačan pogodak ne ispada kad mnogo vektora deli prag", () => {
    // 2000 identičnih vektora (isti prag) ispred traženog
    const isti = uBinarno(lazniVektor("isti"));
    const cilj = lazniVektor("cilj");
    const bitovi = new Uint32Array(2001 * 32);
    for (let i = 0; i < 2000; i++) bitovi.set(isti, i * 32);
    bitovi.set(uBinarno(cilj), 2000 * 32);
    const ix: VektorskiIndeks = { izgradjeno: "x", model: null, broj: 2001, bitovi, akti: new Uint16Array(2001), aktiImena: ["a"] };
    expect(hammingKandidati(ix, cilj, 10)[0]).toBe(2000);
  });
});
