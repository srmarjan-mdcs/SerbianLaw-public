import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { citajR2Indeks } from "../src/vektori";
import { aktiSinonima, ftsUpit, normalizuj, sinonimiUpita } from "../src/normalizacija";
import { datumiPrimene, NAPOMENA, odlozenaNaDatum, odredbaNaDan, OZNAKA_STAVA, oznakaStava, opsegPrefiksa, razlikaPoRecima, spojiPretrage, verzijaNaDan } from "../src/upiti";
import { sazmi } from "../src/sazmi";
import { izvuciIzvode } from "../src/izvodi";
import { jePreopterecenje, jeProlaznaGreska, sPonavljanjem } from "../src/d1";

describe("normalizacija (isti primeri kao skripte/normalizacija.py)", () => {
  const primeri: [string, string][] = JSON.parse(readFileSync(new URL("./normalizacija.json", import.meta.url), "utf8"));
  for (const [ulaz, izlaz] of primeri) it(ulaz, () => expect(normalizuj(ulaz)).toBe(izlaz));
});

describe("oznaka stava", () => {
  it("broj ostaje broj, stav sa slovom ostaje tekst", () => {
    expect(oznakaStava("zinp/cl-60/st-2")).toBe(2);
    expect(oznakaStava("krivicni-zakonik/cl-112/st-21a")).toBe("21a");
    expect(oznakaStava("zinp/cl-60")).toBeNull();
  });
  it("unos: „2“ i „21a“, ne „0“, „2.“ ni „a“", () => {
    expect(["2", "21a", "0", "2.", "a", "2/t-1"].map((x) => OZNAKA_STAVA.test(x))).toEqual([true, true, false, false, false, false]);
  });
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

describe("FTS upit: sinonimi i pomoćne reči", () => {
  it("upitne i pomoćne reči se izostavljaju, ako ostane nešto drugo", () => {
    expect(ftsUpit("koliko traje mandat")).toBe('"traj"* AND "mand"*');
    expect(ftsUpit("koliko je")).toBe('"koli"* AND "je"');
  });
  it("sinonim: potpis → izjave birača", () => {
    expect(ftsUpit("broj potpisa")).toBe('("potpi"* OR ("izja"* AND "bira"* AND "podrza"*) OR ("izja"* AND "bira"*))');
    expect(sinonimiUpita("потписи подршке")).toEqual(["izjava birača da podržava", "izjave birača"]);
  });
  it("akti grupe sinonima dobijaju prednost u rangiranju", () => {
    expect([...aktiSinonima("broj potpisa za kandidata")].sort()).toEqual(["zinp", "zipr", "zjbs", "zli"]);
    expect(aktiSinonima("rok za žalbu").size).toBe(0);
  });
  it("sinonim ograničen na akte ne važi za pretragu drugog akta", () => {
    expect(ftsUpit("elektronski potpis", "AND", "zoo")).toBe('"elektrons"* AND "potp"*');
    expect(sinonimiUpita("potpis", "zoo")).toEqual([]);
    expect(sinonimiUpita("potpis", "zipr").length).toBe(2);
  });
});

describe("odložena primena", () => {
  it("datumi iz odredbe", () => {
    expect(datumiPrimene("Ovaj zakon stupa na snagu osmog dana, osim čl. 3. i 4. koji se primenjuju od 1. januara 2028. godine.")).toEqual(["2028-01-01"]);
    expect(datumiPrimene("primenjuje se od 15. septembra 2027. godine")).toEqual(["2027-09-15"]);
  });
});

describe("poruka o odloženoj primeni", () => {
  const o = (tekst: string) => ({ glasnik: "1/2026", odredba: "x/cl-9/st-1", tekst });
  it("budući kalendarski datum: upozorenje", () =>
    expect(odlozenaNaDatum([o("primenjuje se od 1. januara 2028. godine")], "2026-12-06")).toContain("Pažnja"));
  it("prošao datum: primena počela", () =>
    expect(odlozenaNaDatum([o("primenjuje se od 1. januara 2028. godine")], "2028-02-01")).toContain("već počela"));
  it("bez kalendarskog datuma: ne tvrdi da je počela", () => {
    const s = odlozenaNaDatum([o("primenjuje se po isteku šest meseci od dana stupanja na snagu")], "2026-12-06");
    expect(s).not.toContain("već počela");
    expect(s).toContain("nije kalendarski određen");
  });
});

describe("sažet MCP odgovor", () => {
  it("kratak citat, bez ponovljene napomene i skora", () => {
    const c = { id: "a/cl-1", akt: "a", oznaka: "A, član 1.", glasnik: "br. 1/2020", pis_url: "https://p", izvor_url: "https://i", repo_url: "https://g", eli: "/eli" };
    expect(sazmi({ rezultati: [{ citat: c, skor: 1, tekst: null }], napomena: NAPOMENA })).toEqual({
      rezultati: [{ citat: { id: "a/cl-1", akt: "a", oznaka: "A, član 1.", glasnik: "br. 1/2020", eli: "/eli", url: "https://p" }, tekst: null }],
    });
  });
});

describe("verzija odredbe na dan", () => {
  const stara = { vazi_od: "2026-08-01", vazi_od_tacno: 0, vazi_do: "2026-12-26" };
  const nova = { vazi_od: "2026-12-26", vazi_od_tacno: 1, vazi_do: null };
  it("interval je poluotvoren: na dan primene važi novi tekst", () => {
    expect(verzijaNaDan([nova, stara], "2026-12-25").verzija).toBe(stara);
    expect(verzijaNaDan([nova, stara], "2026-12-26").verzija).toBe(nova);
  });
  it("pre prve poznate verzije tekst je nepoznat, osim kad je odredba tada tek dodata", () => {
    expect(verzijaNaDan([nova, stara], "2026-07-01")).toEqual({ verzija: null, poznato: false });
    expect(verzijaNaDan([nova], "2026-12-25")).toEqual({ verzija: null, poznato: true });
  });
  it("između dve poznate verzije može biti nepoznata međuverzija", () => {
    const posle = { ...nova, vazi_od: "2027-01-10", vazi_od_tacno: 0 };
    expect(verzijaNaDan([posle, stara], "2027-01-01")).toEqual({ verzija: null, poznato: false });
  });
  it("obrisana odredba: posle brisanja je nema, a tokom nepoznate međuverzije se ne zna", () => {
    const brisana = { ...stara, nema_od: "2027-01-10" };
    expect(verzijaNaDan([brisana], "2026-12-25").verzija).toBe(brisana);
    expect(verzijaNaDan([brisana], "2027-01-01")).toEqual({ verzija: null, poznato: false });
    expect(verzijaNaDan([brisana], "2027-01-10")).toEqual({ verzija: null, poznato: true });
  });
  it("prazna lista verzija", () => expect(verzijaNaDan([], "2027-01-01")).toEqual({ verzija: null, poznato: false }));
  it("član iz kog je obrisan stav ima poznat važeći tekst", () => {
    const red = (id: string, r: object) => ({ odredba_id: id, verzija: "71/2026", tekst_hash: "", tekst: "staro", ...stara, ...r });
    const sve = new Map([
      ["z/cl-1/st-1", [red("z/cl-1/st-1", { ...nova, verzija: "123/2026", tekst: null }), red("z/cl-1/st-1", {})]],
      ["z/cl-1/st-2", [red("z/cl-1/st-2", { nema_od: "2026-12-26" })]],
    ]);
    const vazeci = new Map([["z/cl-1/st-1", "novo"]]);
    const o = { id: "z/cl-1", nivo: "clan" } as const;
    expect(odredbaNaDan(o, sve, vazeci, "2027-01-05")).toMatchObject({ poznato: true, tekst: "novo", ranija: null });
    expect(odredbaNaDan(o, sve, vazeci, "2026-12-01")).toMatchObject({ poznato: true, tekst: "staro\nstaro" });
  });
  it("član koji poslednja izmena nije dirala ima poznat tekst i pre nje", () => {
    const red = { odredba_id: "z/cl-1/st-1", verzija: "109/2025", vazi_od: "2014-07-29", vazi_od_tacno: 0, vazi_do: null, tekst_hash: "", tekst: null };
    const sve = new Map([["z/cl-1/st-1", [red]]]);
    const naDan = (datum: string, akt: string | null) =>
      odredbaNaDan({ id: "z/cl-1", nivo: "clan" }, sve, new Map([["z/cl-1/st-1", "tekst"]]), datum, akt);
    expect(naDan("2020-01-01", "2026-01-01")).toMatchObject({ poznato: true, tekst: "tekst", vazi_od: "2014-07-29" });
    expect(naDan("2010-01-01", "2026-01-01")).toMatchObject({ poznato: false, tekst: null, vazi_od: "2014-07-29" });
    expect(naDan("2020-01-01", null)).toMatchObject({ poznato: true });
    // na dan posle poslednje izmene i kad je datum isti kao za akt važi pravilo po aktu
    expect(naDan("2026-06-01", "2026-01-01")).toBeNull();
    expect(naDan("2010-01-01", "2014-07-29")).toBeNull();
    // član menjan posle poslednje izmene akta (usklađeni iznosi): između te dve izmene tekst nije poznat
    expect(naDan("2013-01-01", "2012-01-01")).toMatchObject({ poznato: false, tekst: null, vazi_od: "2014-07-29" });
    expect(naDan("2015-01-01", "2012-01-01")).toBeNull();
  });
});

describe("razlika po rečima", () => {
  it("označava obrisano i dodato", () => {
    const r = razlikaPoRecima("rok od 30 dana", "rok od 45 dana");
    expect(r.filter((d) => d.tip !== "isto").map((d) => d.tekst)).toEqual(["30", "45"]);
  });
});

import { DIM, hammingKandidati, lazniVektor, pretraziVektore, uBinarno, uBinarnoProj, type VektorskiIndeks } from "../src/vektori";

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
    const ix: VektorskiIndeks = { izgradjeno: "x", model: null, broj: vektori.length, reci: 32, bitovi, proj: null, akti, aktiImena: ["a", "b"], aktiBaze: null, izvor: "d1" };
    expect(hammingKandidati(ix, vektori[123], 5)[0]).toBe(123);
    expect(hammingKandidati(ix, vektori[123], 5, 0).every((i) => i % 2 === 0)).toBe(true);
  });
  it("filter akta kad akt ima manje vektora od traženog broja kandidata", () => {
    const vektori = Array.from({ length: 400 }, (_, i) => lazniVektor(`v ${i}`));
    const bitovi = new Uint32Array(vektori.length * 32);
    vektori.forEach((v, i) => bitovi.set(uBinarno(v), i * 32));
    const akti = Uint16Array.from(vektori, (_, i) => (i < 50 ? 1 : 0)); // akt 1: 50 vektora
    const ix: VektorskiIndeks = { izgradjeno: "x", model: null, broj: vektori.length, reci: 32, bitovi, proj: null, akti, aktiImena: ["a", "b"], aktiBaze: null, izvor: "d1" };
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
    const ix: VektorskiIndeks = { izgradjeno: "x", model: null, broj: 2001, reci: 32, bitovi, proj: null, akti: new Uint16Array(2001), aktiImena: ["a"], aktiBaze: null, izvor: "d1" };
    expect(hammingKandidati(ix, cilj, 10)[0]).toBe(2000);
  });
});

describe("PCA projekcija (isto kao binarno_proj u skripte/vektori_zajednicko.py)", () => {
  const p: { bitova: number; upiti: { tekst: string; bajtovi: number[] }[] } = JSON.parse(
    readFileSync(new URL("./projekcija.json", import.meta.url), "utf8"),
  );
  // sintetička projekcija, ista kao u Pythonu koji je napravio projekcija.json
  const w = new Float32Array(p.bitova * 1024);
  for (let i = 0; i < p.bitova; i++) w.set(lazniVektor(`w ${i}`), i * 1024);
  const mu = lazniVektor("mu").map((x) => x / 10);
  for (const u of p.upiti) {
    it(`bitovi projekcije: ${u.tekst}`, () => {
      expect([...new Uint8Array(uBinarnoProj(lazniVektor(u.tekst), mu, w).buffer)]).toEqual(u.bajtovi);
    });
  }
  it("Hamming nad projekcijom nalazi isti vektor i poštuje filter akta", () => {
    const vektori = Array.from({ length: 500 }, (_, i) => lazniVektor(`stav ${i}`));
    const reci = p.bitova / 32;
    const bitovi = new Uint32Array(vektori.length * reci);
    vektori.forEach((v, i) => bitovi.set(uBinarnoProj(v, mu, w), i * reci));
    const akti = Uint16Array.from(vektori, (_, i) => i % 2);
    const ix: VektorskiIndeks = { izgradjeno: "x", model: null, broj: vektori.length, reci, bitovi, proj: { mu, w }, akti, aktiImena: ["a", "b"], aktiBaze: null, izvor: "d1" };
    expect(hammingKandidati(ix, vektori[123], 5)).toContain(123);
    expect(hammingKandidati(ix, vektori[124], 50, 1).every((i) => i % 2 === 1)).toBe(true);
  });
});

describe("vektori.ord iz mesta u indeksu", () => {
  const akti = Uint16Array.from([1, 1, 0, 2, 2, 2]); // redosled akata u indeksu nije redosled imena
  it("format 4: početak opsega akta + redni broj stava u aktu", async () => {
    const { ordoviMesta } = await import("../src/vektori");
    const ix = { akti, aktiBaze: [2 ** 53 - 131072, 131072, 0] };
    expect(ordoviMesta(ix, [5, 0, 1, 2, 3])).toEqual([2, 131072, 131073, 2 ** 53 - 131072, 0]);
  });
  it("format 3: ord je mesto u indeksu", async () => {
    const { ordoviMesta } = await import("../src/vektori");
    expect(ordoviMesta({ akti, aktiBaze: null }, [5, 0])).toEqual([5, 0]);
  });
});

describe("prednost zakona u semantičkoj pretrazi", () => {
  // tri stava sa skoro istim kosinusom; pun binarni indeks, bez projekcije
  const upit = lazniVektor("upit");
  const red = (id: string, ord: number, skala: number) => ({
    ord, odredba_id: id, skala, int8: Array.from(upit, (x) => Math.round(x * 1000) & 0xff),
  });
  const redovi = [red("pravilnik/cl-1/st-1", 0, 0.00100), red("zakon/cl-1/st-1", 1, 0.00099), red("zakon/cl-2/st-1", 2, 0.0005)];
  const db = { prepare: () => ({ bind: () => ({ all: async () => ({ results: redovi }) }) }) } as unknown as D1Database;
  const ix = {
    broj: 3, reci: DIM / 32, bitovi: new Uint32Array(3 * DIM / 32), proj: null, akti: Uint16Array.of(0, 1, 1),
    aktiImena: ["pravilnik", "zakon"], aktiBaze: [0, 1], izgradjeno: "", model: null, izvor: "d1" as const,
  };
  const dodatak = (akt: string) => (akt === "zakon" ? 0.02 : 0);

  it("podiže zakon sa skoro istim skorom, a ne i slab pogodak iz zakona", async () => {
    expect((await pretraziVektore(db, ix, upit, 3)).map((r) => r.id)[0]).toBe("pravilnik/cl-1/st-1");
    expect((await pretraziVektore(db, ix, upit, 3, undefined, dodatak)).map((r) => r.id))
      .toEqual(["zakon/cl-1/st-1", "pravilnik/cl-1/st-1", "zakon/cl-2/st-1"]);
  });

  it("dodatak važi pre sečenja na k", async () => {
    expect((await pretraziVektore(db, ix, upit, 1, undefined, dodatak)).map((r) => r.id)).toEqual(["zakon/cl-1/st-1"]);
  });
});

describe("spojiMeta", () => {
  it("spaja delove koje pravi vektori_lokalno.podeli_meta", async () => {
    const { spojiMeta } = await import("../src/vektori");
    expect(spojiMeta({ akti: "[1]" }, "akti")).toBe("[1]");
    expect(spojiMeta({ akti_delova: "3", "akti.0": "[\"a", "akti.1": "\", \"", "akti.2": "b\"]" }, "akti")).toBe('["a", "b"]');
    expect(() => spojiMeta({ akti_delova: "2", "akti.0": "x" }, "akti")).toThrow();
  });
});

describe("ponavljanje prolaznih grešaka D1", () => {
  it("prepoznaje preopterećenje i ostale prolazne greške, ali ne SQL greške", () => {
    expect(jeProlaznaGreska(new Error("D1_ERROR: D1 DB is overloaded. Requests queued for too long."))).toBe(true);
    expect(jePreopterecenje(new Error("D1 DB is overloaded. Too many requests queued."))).toBe(true);
    expect(jeProlaznaGreska(new Error("Network connection lost."))).toBe(true);
    expect(jeProlaznaGreska(new Error("D1_ERROR: no such table: nalazi"))).toBe(false);
    expect(jePreopterecenje(new Error("Network connection lost."))).toBe(false);
  });

  it("ponavlja prolaznu grešku, a SQL grešku odmah prosleđuje", async () => {
    let n = 0;
    const r = await sPonavljanjem(async () => {
      if (++n < 3) throw new Error("D1 DB is overloaded. Requests queued for too long.");
      return "ok";
    }, 4, 1);
    expect([r, n]).toEqual(["ok", 3]);
    let m = 0;
    await expect(sPonavljanjem(async () => { m++; throw new Error("no such column: x"); }, 4, 1)).rejects.toThrow("no such column");
    expect(m).toBe(1);
    let k = 0;
    await expect(sPonavljanjem(async () => { k++; throw new Error("D1 DB is overloaded"); }, 3, 1)).rejects.toThrow("overloaded");
    expect(k).toBe(3);
  });
});

describe("vektorski indeks iz R2 (isti format kao r2_indeks u skripte/vektori_zajednicko.py)", () => {
  // mali indeks pravi Python funkcija iz produkcijske skripte, pa test hvata svako razilaženje formata
  const py = `
import sys, json, numpy as np
sys.path.insert(0, "skripte")
from vektori_zajednicko import r2_indeks
rng = np.random.default_rng(1)
broj, bitova, dim = 5, 64, 1024
mu = rng.standard_normal(dim).astype("<f4"); w = rng.standard_normal((bitova, dim)).astype("<f4")
bm = rng.integers(0, 256, (broj, bitova // 8), dtype=np.uint8); akti = np.array([0, 1, 1, 2, 0], "<u2")
z = {"format": "4", "izgradjeno": "2026-12-13T21:00:00+00:00", "otisak_korpusa": "x", "broj": broj, "dim": dim, "proj_bitova": bitova}
b = r2_indeks(z, [("mu", mu.tobytes()), ("w", w.tobytes()), ("bitovi", bm.tobytes()), ("akti", akti.tobytes())])
sys.stdout.write(json.dumps({"hex": b.hex(), "mu0": float(mu[0]), "w_poslednji": float(w[-1, -1]), "bitovi": bm.tobytes().hex()}))
`;
  const izlaz = JSON.parse(execFileSync("python3", ["-c", py], { cwd: new URL("..", import.meta.url), encoding: "utf8" }));
  const bajtovi = Uint8Array.from(izlaz.hex.match(/../g).map((h: string) => parseInt(h, 16)));
  const meta = { format: "4", izgradjeno: "2026-12-13T21:00:00+00:00", broj: "5", akti: JSON.stringify(["a", "b", "c"]), akti_baze: "[131072,0,262144]", workers_ai_model: "@cf/baai/bge-m3" };

  it("čita projekciju, binarne vektore i akte bez kopiranja", () => {
    const ix = citajR2Indeks(bajtovi.buffer, meta);
    expect(ix.izvor).toBe("r2");
    expect([ix.broj, ix.reci, ix.aktiImena]).toEqual([5, 2, ["a", "b", "c"]]);
    expect(Array.from(ix.akti)).toEqual([0, 1, 1, 2, 0]);
    expect(ix.proj!.mu[0]).toBeCloseTo(izlaz.mu0, 6);
    expect(ix.proj!.w[64 * 1024 - 1]).toBeCloseTo(izlaz.w_poslednji, 6);
    expect(Buffer.from(new Uint8Array(ix.bitovi.buffer, ix.bitovi.byteOffset, ix.bitovi.byteLength)).toString("hex")).toBe(izlaz.bitovi);
    expect(ix.bitovi.buffer).toBe(bajtovi.buffer);
  });

  it("oštećene ili nepotpune akti_baze se odbijaju pri učitavanju", () => {
    expect(citajR2Indeks(bajtovi.buffer, meta).aktiBaze).toEqual([131072, 0, 262144]);
    for (const akti_baze of ["[131072,0]", "{}", "null", "[131072,0,1.5]"])
      expect(() => citajR2Indeks(bajtovi.buffer, { ...meta, akti_baze })).toThrow("akti_baze");
    const { akti_baze: _, ...bez } = meta;
    expect(() => citajR2Indeks(bajtovi.buffer, bez)).toThrow("akti_baze");
  });

  it("oštećen ili skraćen objekat daje jasnu grešku", () => {
    expect(() => citajR2Indeks(new ArrayBuffer(5), meta)).toThrow("samo 5 B");
    expect(() => citajR2Indeks(bajtovi.slice(0, 40).buffer, meta)).toThrow("duže od fajla");
    expect(() => citajR2Indeks(bajtovi.slice(0, bajtovi.length - 16).buffer, meta)).toThrow("neispravan deo");
  });

  it("odbija objekat iz drugog izdanja nego što kaže D1", () => {
    expect(() => citajR2Indeks(bajtovi.buffer, { ...meta, izgradjeno: "2026-12-14T00:00:00+00:00" })).toThrow("nije izdanje iz D1");
  });
});

describe("„počinje sa“ bez LIKE (D1 odbija LIKE obrazac duži od 50 bajtova)", () => {
  const akt = "zakon-o-poreskom-postupku-i-poreskoj-administraciji";
  it("opseg obuhvata tačno ID-jeve ispod prefiksa", () => {
    const [od, doP] = opsegPrefiksa(akt + "/");
    const u = (id: string) => id >= od && id < doP;
    expect(u(`${akt}/cl-173a`)).toBe(true);
    expect(u(`${akt}/cl-1/st-2/t-3`)).toBe(true);
    expect(u(akt)).toBe(false);
    expect(u(`${akt}-dodatak/cl-1`)).toBe(false);
    const [od2, do2] = opsegPrefiksa(`${akt}/cl-17/`);
    expect(`${akt}/cl-17/st-1` >= od2 && `${akt}/cl-17/st-1` < do2).toBe(true);
    expect(`${akt}/cl-173a` >= od2 && `${akt}/cl-173a` < do2).toBe(false);
  });
  it("upiti Workera ne koriste LIKE ni GLOB", () => {
    for (const f of ["upiti.ts", "vektori.ts", "pristup.ts", "index.ts", "mcp.ts"]) {
      const kod = readFileSync(new URL(`../src/${f}`, import.meta.url), "utf8").split("\n").filter((l) => !l.trim().startsWith("//")).join("\n");
      expect(kod, f).not.toMatch(/\b(LIKE|GLOB)\s+\?/);
    }
  });
});

describe("izvodi upućivanja na druge propise", () => {
  const ZIO = "Zakon o izvršenju i obezbeđenju";
  it("opšte upućivanje bez broja člana, sa shodnom primenom", () => {
    const r = izvuciIzvode("U izvršnom postupku i postupku obezbeđenja shodno se primenjuje zakon kojim se uređuje parnični postupak, ako ovim ili drugim zakonom nije drugačije određeno.", ZIO);
    expect(r).toHaveLength(1);
    expect(r[0]).toMatchObject({ cilj: "zakon kojim se uređuje parnični postupak", shodno: true });
  });
  it("padež i „kojima“ daju isti normalizovan cilj; izvod je samo rečenica sa upućivanjem", () => {
    const r = izvuciIzvode("Javni izvršitelji su isključivo nadležni za izvršenje rešenja. Na postupak prinudnog izvršenja shodno se primenjuju odredbe zakona kojima se uređuje naplata sudskih taksi.", ZIO);
    expect(r.map((x) => x.cilj)).toEqual(["zakon kojim se uređuje naplata sudskih taksi"]);
    expect(r[0].izvod.startsWith("Na postupak prinudnog izvršenja")).toBe(true);
  });
  it("rep cilja se seče na „i odredbe ovog zakona“", () => {
    const r = izvuciIzvode("Na postupak obezbeđenja shodno se primenjuju odredbe zakona kojim se uređuje parnični postupak i odredbe ovog zakona, ako odredbama ovog dela zakona nije drukčije određeno.", ZIO);
    expect(r[0].cilj).toBe("zakon kojim se uređuje parnični postupak");
  });
  it("naziv akta i neposredna primena (bez „shodno“)", () => {
    const r = izvuciIzvode("Potraživanja zastarevaju u skladu sa Zakonom o obligacionim odnosima.");
    expect(r[0]).toMatchObject({ cilj: "zakon o obligacionim odnosima", izraz: "Zakonom o obligacionim odnosima", shodno: false });
  });
  it("upućivanje na isti akt se izostavlja", () => {
    expect(izvuciIzvode("Odredbe ovog zakona o prigovoru shodno se primenjuju i na žalbu.", ZIO)).toEqual([]);
    expect(izvuciIzvode("Ovo pravo uređuje Zakon o izvršenju i obezbeđenju.", ZIO)).toEqual([]);
  });
  it("dugačka rečenica se skraćuje oko izraza", () => {
    const duga = "A".repeat(400) + " primenjuje se zakon kojim se uređuje hipoteka " + "B".repeat(400) + ".";
    const r = izvuciIzvode(duga);
    expect(r[0].izvod.length).toBeLessThanOrEqual(282);
    expect(r[0].izvod).toContain("zakon kojim se uređuje hipoteka");
  });
});

describe("više pravnih pitanja u jednom pozivu", () => {
  const pretraga = (upit: string, ids: string[], ceo: number): any => ({
    upit, rezim: "semanticki", semantika: "d1", napomene: ["ista napomena"], vazenje_akata: { [ids[0].split("/")[0]]: { status: "vazi" } },
    rezultati: ids.map((id, i) => ({ citat: { id }, ...(i < ceo ? { tekst: `tekst ${id}` } : { isecak: "…" }) })),
  });
  it("ceo tekst istog stava se daje jednom, a isečak ne zamenjuje ceo tekst", () => {
    const r = spojiPretrage([pretraga("a", ["x/cl-1/st-1", "x/cl-2/st-1"], 1), pretraga("b", ["x/cl-2/st-1", "x/cl-1/st-1"], 2), pretraga("c", ["y/cl-1/st-1"], 1)]);
    expect(r.pitanja.map((p) => p.upit)).toEqual(["a", "b", "c"]);
    expect(r.pitanja[1].rezultati).toEqual([{ citat: { id: "x/cl-2/st-1" }, tekst: "tekst x/cl-2/st-1" }, { id: "x/cl-1/st-1", vec_navedeno_uz: "a" }]);
    expect(Object.keys(r.vazenje_akata)).toEqual(["x", "y"]);
    expect(r.napomene).toEqual(["ista napomena"]);
  });
});
