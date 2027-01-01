// Sajt za pregled propisa: pretraga, citati, tekst na dan i poređenje verzija.
// Bez biblioteka; stranice rade i bez JavaScript-a (tekst, linkovi, veze).
"use strict";

// ------------------------------------------------------------------ normalizacija
// Ista pravila kao mcp/src/normalizacija.ts (ćirilica → latinica, bez dijakritika).
const CIR_LAT = { а: "a", б: "b", в: "v", г: "g", д: "d", ђ: "đ", е: "e", ж: "ž", з: "z", и: "i", ј: "j", к: "k", л: "l", љ: "lj", м: "m", н: "n", њ: "nj", о: "o", п: "p", р: "r", с: "s", т: "t", ћ: "ć", у: "u", ф: "f", х: "h", ц: "c", ч: "č", џ: "dž", ш: "š" };
const BEZ_DIJAKRITIKA = { đ: "dj", č: "c", ć: "c", š: "s", ž: "z" };

function normalizuj(tekst) {
  let s = "";
  for (const ch of tekst.normalize("NFC").toLowerCase()) s += CIR_LAT[ch] ?? ch;
  let t = "";
  for (const ch of s) t += BEZ_DIJAKRITIKA[ch] ?? ch;
  return t.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^0-9a-z]+/g, " ").trim().replace(/\s+/g, " ");
}

/** Reči upita kao prefiksi (gruba zamena za padeže, kao ftsUpit u API-ju). */
function prefiksi(upit) {
  return normalizuj(upit).split(" ").filter((r) => r.length > 1).slice(0, 12)
    .map((r) => (/^\d+$/.test(r) || r.length < 5 ? r : r.slice(0, Math.max(4, r.length - 2))));
}

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}

/** Označava reči teksta koje počinju nekim prefiksom upita (radi i za ćirilični upit). */
function istakni(tekst, sviPref) {
  const pref = sviPref.filter((p) => p.length >= 3); // bez „za“, „i“, „od“…
  if (!pref.length) return esc(tekst);
  return tekst.split(/(\s+)/).map((rec) => {
    const n = normalizuj(rec);
    const pogodak = n && pref.some((p) => (/^\d+$/.test(p) ? n === p : n.startsWith(p)));
    return pogodak ? `<mark>${esc(rec)}</mark>` : esc(rec);
  }).join("");
}

function datumSr(iso) {
  if (!iso) return "nepoznat";
  const [g, m, d] = iso.slice(0, 10).split("-").map(Number);
  return `${d}. ${m}. ${g}.`;
}

function danas() {
  const d = new Date();
  return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

function sidro(id) {
  return id.includes("/") ? id.split("/").slice(1).join("-") : id;
}

async function kopiraj(tekst, dugme) {
  try {
    await navigator.clipboard.writeText(tekst);
    if (dugme) { const st = dugme.textContent; dugme.textContent = "Kopirano"; setTimeout(() => (dugme.textContent = st), 1500); }
  } catch {
    window.prompt("Kopirajte:", tekst);
  }
}

// ------------------------------------------------------------------ pretraga

let rezervniIndeks = null;
async function ucitajRezervni() {
  if (!rezervniIndeks) {
    const r = await fetch("/pretraga.json");
    if (!r.ok) throw new Error("rezervni indeks nije dostupan");
    rezervniIndeks = await r.json();
    for (const s of rezervniIndeks.stavovi) s.reci = normalizuj(`${s.naslov ?? ""} ${s.tekst}`).split(" ");
  }
  return rezervniIndeks;
}

function pretraziLokalno(ind, upit, akt, limit = 20) {
  const pref = prefiksi(upit);
  const pogadja = (reci, p) => (/^\d+$/.test(p) ? reci.includes(p) : reci.some((r) => r.startsWith(p)));
  let rez = [];
  for (const s of ind.stavovi) {
    if (akt && s.akt !== akt) continue;
    const broj = pref.filter((p) => pogadja(s.reci, p)).length;
    if (broj) rez.push({ s, broj });
  }
  const svi = rez.filter((r) => r.broj === pref.length);
  rez = (svi.length ? svi : rez).sort((a, b) => b.broj - a.broj).slice(0, limit);
  return rez.map(({ s }) => {
    const a = ind.akti[s.akt];
    return {
      citat: { id: s.id, oznaka: s.oznaka, akt: s.akt, naziv_akta: a.naziv, clan: s.clan, stav: s.stav, eli: a.eli, pis_url: a.pis_url },
      naslov_clana: s.naslov, isecak: s.tekst, verzija: a.verzija,
    };
  });
}

// Mali indeks (odredba → nalazi, par KB) za značke uz rezultate; učitava se jednom.
let indeksNalaza = null;
function ucitajIndeksNalaza() {
  indeksNalaza ??= fetch("/nalazi-indeks.json").then((r) => (r.ok ? r.json() : null)).catch(() => null)
    .then((d) => d ?? { nalazi: {}, statusi: {} });
  return indeksNalaza;
}

/** „Član 5“; akti bez članova: „Tačka 5“, „Odeljak II, tačka 1“, „Tekst akta“ (kao alati/bez_clanova.py). */
function nazivJedinice(c) {
  // drugo i dalja pojavljivanja istog broja (aneks, dodatak) imaju id „cl-4-p2“; isto kao mcp/src/upiti.ts
  const p = /\/(?:cl|tac|odl)-[^/]+-p(\d+)(?:\/|$)/.exec(c.id);
  return osnovniNaziv(c) + (p ? ` (${p[1]}. pojavljivanje u tekstu)` : "");
}

function osnovniNaziv(c) {
  const deo = c.id.split("/")[1] ?? "";
  if (deo === "tekst") return "Tekst akta";
  if (deo.startsWith("odl-")) return `Odeljak ${c.clan}`;
  if (!deo.startsWith("tac-")) return `Član ${c.clan}`;
  const crta = c.clan.lastIndexOf("-");
  return crta < 0 ? `Tačka ${c.clan}` : `Odeljak ${c.clan.slice(0, crta)}, tačka ${c.clan.slice(crta + 1)}`;
}

function karticaRezultata(r, pref, nalazi, statusi) {
  const c = r.citat;
  const link = `/propisi/${encodeURIComponent(c.akt)}/#${sidro(c.id)}`;
  const jedinica = nazivJedinice(c);
  const mesto = c.stav ? `${jedinica}, stav ${c.stav}` : jedinica;
  const zn = (nalazi[c.id] ?? []).map((n) => `<a class="znacka-link" href="/nalazi/#${esc(n.id)}"><span class="znacka">${esc(n.id)}: ${esc((statusi[n.status] ?? n.status).toLowerCase())}</span></a>`).join(" ");
  return `<article class="kartica rezultat">
<div class="mali sivo">${esc(c.naziv_akta)}</div>
<h3><a href="${link}">${esc(mesto)}</a>${r.naslov_clana ? ` <span class="naslov-clana">${esc(r.naslov_clana)}</span>` : ""}</h3>
<p>${istakni(r.isecak ?? "", pref)}</p>
<div class="red oznake">
${r.verzija ? `<span class="znacka">tekst zaključno sa ${esc(r.verzija)}</span>` : c.verzija_teksta ? `<span class="znacka">${esc(c.verzija_teksta)}</span>` : ""}${zn}
${c.pis_url ? `<a href="${esc(c.pis_url)}" rel="noopener">PIS</a>` : ""}
${c.eli ? `<span title="European Legislation Identifier">ELI <code>${esc(c.eli)}</code></span>` : ""}
<button type="button" class="dugme malo" data-kopiraj="${esc(c.oznaka + (c.glasnik ? ` (${c.glasnik})` : ""))}">Kopiraj citat</button>
</div>
</article>`;
}

let brojPretrage = 0;
let prekidPretrage = null;

async function pretrazi(forma) {
  // Brzi uzastopni upiti: prethodni zahtev se prekida, a zakasneli odgovor se ne prikazuje.
  const moj = ++brojPretrage;
  prekidPretrage?.abort();
  prekidPretrage = new AbortController();
  const izlaz = document.getElementById("rezultati");
  const p = new URLSearchParams(new FormData(forma));
  const upit = (p.get("q") ?? "").trim();
  if (upit.length < 2) return;
  const rezim = p.get("rezim") || "semanticki";
  const akt = p.get("akt") || "";
  izlaz.innerHTML = `<p class="sivo">Pretražujem…</p>`;
  let rezultati = [], napomena = "", lokalno = false;
  try {
    const q = new URLSearchParams({ q: upit, rezim, limit: "20" });
    if (akt) q.set("akt", akt);
    const r = await fetch(`/api/v1/pretraga?${q}`, { headers: { accept: "application/json" }, signal: prekidPretrage.signal });
    if (!r.ok || !(r.headers.get("content-type") ?? "").includes("json")) throw new Error(String(r.status));
    const d = await r.json();
    rezultati = d.rezultati;
    if (d.napomene?.length) napomena = d.napomene.join(" ");
  } catch (greska) {
    if (greska?.name === "AbortError" || moj !== brojPretrage) return;
    try {
      rezultati = pretraziLokalno(await ucitajRezervni(), upit, akt);
      lokalno = true;
      napomena = rezim === "tekst" ? "" : "Pretraga po smislu trenutno nije dostupna, pa su prikazani rezultati pretrage po rečima.";
    } catch {
      izlaz.innerHTML = `<p class="obavestenje upozorenje">Pretraga trenutno nije dostupna. Pokušajte ponovo za nekoliko minuta ili otvorite <a href="/propisi/">spisak propisa</a>.</p>`;
      return;
    }
  }
  const { nalazi, statusi } = await ucitajIndeksNalaza();
  if (moj !== brojPretrage) return;
  const pref = prefiksi(upit);
  const opis = lokalno ? "po rečima" : ({ semanticki: "po smislu", tekst: "po rečima", hibrid: "po smislu i po rečima" }[rezim] ?? "");
  izlaz.innerHTML =
    `<h2 class="mali sivo naslov-rezultata">${rezultati.length ? `Pronađeno ${rezultati.length} stavova, ${opis}` : "Nema rezultata"}</h2>` +
    (napomena ? `<p class="obavestenje">${esc(napomena)}</p>` : "") +
    rezultati.map((r) => karticaRezultata(r, pref, nalazi, statusi)).join("");
}

function pokreniPretragu() {
  const forma = document.getElementById("forma-pretrage");
  if (!forma) return;
  const popuni = () => {
    const p = new URLSearchParams(location.search);
    forma.q.value = p.get("q") ?? "";
    const rezim = p.get("rezim") ?? "semanticki";
    for (const r of forma.querySelectorAll("input[name=rezim]")) r.checked = r.value === rezim;
    forma.akt.value = p.get("akt") ?? "";
    if (forma.q.value) pretrazi(forma);
  };
  forma.addEventListener("submit", (ev) => {
    ev.preventDefault();
    const p = new URLSearchParams(new FormData(forma));
    if (!p.get("akt")) p.delete("akt");
    history.pushState(null, "", `/?${p}`);
    pretrazi(forma);
  });
  addEventListener("popstate", popuni);
  popuni();
}

// ------------------------------------------------------------------ propis: citat i link

function alatkeStava(stav) {
  if (!stav || stav.querySelector(".alatke-stava")) return;
  const url = `${location.origin}${location.pathname}#${stav.id}`;
  // naziv akta i glasnik su jednom na #tekst-akta, stav nosi samo svoj deo (izgradi.py, strana_akta)
  const akt = document.getElementById("tekst-akta").dataset;
  const id = `${akt.akt}/${stav.dataset.id}`;
  const citat = stav.dataset.c ? `${akt.naziv}, ${stav.dataset.c} (${akt.glasnik})` : "";
  const div = document.createElement("div");
  div.className = "alatke-stava";
  div.innerHTML = `<code>${esc(id)}</code>
<button type="button" class="dugme malo" data-kopiraj="${esc(citat)}">Kopiraj citat</button>
<button type="button" class="dugme malo" data-kopiraj="${esc(url)}">Kopiraj link</button>` +
    (navigator.share ? `<button type="button" class="dugme malo" data-podeli="${esc(url)}">Podeli</button>` : "");
  stav.querySelector(".tekst").append(div);
}

function pokreniCitate() {
  const tekst = document.getElementById("tekst-akta");
  if (!tekst) return;
  const izHasha = () => {
    const el = location.hash ? document.getElementById(decodeURIComponent(location.hash.slice(1))) : null;
    if (el?.classList.contains("stav")) alatkeStava(el);
  };
  addEventListener("hashchange", izHasha);
  izHasha();
}

document.addEventListener("click", (ev) => {
  const k = ev.target.closest("[data-kopiraj]");
  if (k) return kopiraj(k.dataset.kopiraj, k);
  const p = ev.target.closest("[data-podeli]");
  if (p) return navigator.share({ title: document.title, url: p.dataset.podeli }).catch(() => {});
  const u = ev.target.closest("[data-uporedi]");
  if (u) return uporedi(u);
});

// ------------------------------------------------------------------ propis: tekst na dan

/** Isto pravilo kao vazenjeAkta u mcp/src/upiti.ts. */
function vazenje(a, datum) {
  const gl = a.glasnici;
  const prvi = gl[0], poslednji = gl[gl.length - 1];
  const pocetak = prvi?.stupanje_na_snagu ?? prvi?.datum_objave ?? null;
  if (pocetak && datum < pocetak)
    return { status: "akt_nije_bio_na_snazi", tekst: `${a.naziv} (${prvi.broj}) ${prvi.stupanje_na_snagu ? "stupio je na snagu" : "objavljen je"} ${datumSr(pocetak)}, posle izabranog datuma.` };
  const vaziOd = poslednji?.broj === a.verzija ? poslednji.stupanje_na_snagu : null;
  const ist = (a.istorija ?? []).find((v) => (!v.vazi_od || v.vazi_od <= datum) && v.vazi_do && datum < v.vazi_do);
  if (ist && ist.vazi_od)
    return ist.preuzeta
      ? { status: "ranija_verzija", tekst: `Prikazan je raniji tekst (zaključno sa ${ist.verzija}), koji ${datum === danas() ? "važi" : "je važio"} do izmene na snazi od ${datumSr(ist.vazi_do)}. Izmenjeni stavovi su označeni; članovi i stavovi koji su kasnije izostavljeni nisu prikazani.` }
      : { status: "tekst_za_datum_nije_u_korpusu", tekst: `Tekst koji je važio tog dana (zaključno sa ${ist.verzija}) nije u bazi; prikazan je kasniji tekst.` };
  const odlozena = gl.some((g) => g.primena_napomena) ? " Neke odredbe imaju odloženu primenu (vidi „Istorija objavljivanja“)." : "";
  if (vaziOd && datum >= vaziOd) {
    const posle = datum > a.preuzeto ? ` Izabrani datum je posle preuzimanja teksta (${datumSr(a.preuzeto)}); kasnije izmene nisu u bazi.` : "";
    return { status: "na_snazi", tekst: `Prikazani tekst (zaključno sa ${a.verzija}) važi najkasnije od ${datumSr(vaziOd)}.${posle}${odlozena}` };
  }
  if (vaziOd && datum < vaziOd)
    return { status: "tekst_za_datum_nije_u_korpusu", tekst: `Akt je tada bio na snazi, ali prikazani tekst važi tek od ${datumSr(vaziOd)}. Raniji tekst nije u bazi, pa je tekst na izabrani dan mogao biti drugačiji.` };
  return { status: "nepoznato", tekst: `Datum stupanja na snagu poslednje izmene (${a.verzija}) nije u bazi, pa se ne može utvrditi da li prikazani tekst važi ${datumSr(datum)}.` };
}

function verzijaNaDan(lista, datum) {
  return lista.find((v) => (v.vazi_od ?? "0000") <= datum && (!v.vazi_do || datum < v.vazi_do)) ?? null;
}

/** Odredba nije postojala: datum je pre dana kada je tačno poznato da je nastala. */
function nijePostojala(lista, datum) {
  const prva = lista.reduce((x, y) => ((x.vazi_od ?? "") <= (y.vazi_od ?? "") ? x : y));
  return !!prva.vazi_od && !!prva.vazi_od_tacno && datum < prva.vazi_od;
}

/** Za dan pre poslednje izmene akta: članovi koje kasnije izmene nisu dirale imaju isti tekst, ostali se označe.
 *  Vraća rečenicu za obaveštenje, ili null kad se po članovima ne zna više nego za ceo akt. */
function oznaciClanove(a, tekst, datum, status) {
  const od = new Map(Object.entries(a.clanovi_od ?? {}).flatMap(([d, l]) => l.map((id) => [id, d])));
  const trazi = od.size > 0 && (status === "tekst_za_datum_nije_u_korpusu" || status === "nepoznato");
  let isti = 0, svi = 0;
  for (const el of tekst.querySelectorAll("article.clan")) {
    const id = el.dataset.id.split("/").slice(1).join("/");
    if (id.startsWith("izm-")) continue; // samostalni član zakona o izmenama nije deo osnovnog teksta
    const siguran = !!od.get(id) && od.get(id) <= datum;
    svi++;
    if (siguran) isti++;
    el.classList.toggle("mozda-drugaciji", trazi && !siguran);
  }
  if (!trazi || !isti) return null;
  return isti === svi
    ? "Akt je tada bio na snazi, a kasnije izmene nisu dirale nijedan član: prikazani tekst je važio i tog dana."
    : `Akt je tada bio na snazi. Kasnije izmene nisu dirale ${isti} od ${svi} članova, pa je njihov prikazani tekst važio i tog dana. Ostali su označeni: menjani su kasnije ili se to ne može utvrditi, a njihov tadašnji tekst nije u bazi.`;
}

function pokreniDatum() {
  const polje = document.getElementById("datum");
  const pod = document.getElementById("podaci-akta");
  if (!polje || !pod) return;
  const a = JSON.parse(pod.textContent);
  const banner = document.getElementById("vazenje");
  const tekst = document.getElementById("tekst-akta");
  const original = new Map();
  const primeni = (datum, upisi) => {
    if (upisi) {
      const u = new URL(location.href);
      if (datum === danas()) u.searchParams.delete("datum"); else u.searchParams.set("datum", datum);
      history.replaceState(null, "", u);
    }
    const v = vazenje(a, datum);
    banner.hidden = datum === danas() && v.status === "na_snazi";
    banner.className = "obavestenje" + (v.status === "na_snazi" ? "" : " upozorenje");
    banner.textContent = `Stanje na dan ${datumSr(datum)}: ${oznaciClanove(a, tekst, datum, v.status) ?? v.tekst}`.replaceAll("..", ".");
    tekst.classList.toggle("nije-na-snazi", v.status === "akt_nije_bio_na_snazi");
    for (const [id, lista] of Object.entries(a.verzije)) {
      const el = document.getElementById(sidro(id))?.querySelector(".tekst > p");
      if (!el) continue;
      if (!original.has(id)) original.set(id, el.textContent);
      const ver = verzijaNaDan(lista, datum);
      // važeća verzija je ona bez vazi_do; raniji tekst stava sadrži i tačke, pa se spisak tačaka krije
      const ranija = !!ver?.vazi_do, nema = !ver && nijePostojala(lista, datum);
      el.textContent = ranija ? ver.tekst : nema ? "(Ova odredba na izabrani dan nije postojala.)" : original.get(id);
      el.classList.toggle("raniji-tekst", ranija);
      // ostali pasusi važećeg stava (kazna, tekst iza tačaka) i tačke već su u ranijem tekstu
      for (const d of el.parentElement.querySelectorAll(":scope > p, :scope > ol.tacke")) if (d !== el) d.hidden = ranija || nema;
      el.closest(".stav").classList.toggle("izmenjen", ranija || nema);
    }
  };
  const izUrl = new URLSearchParams(location.search).get("datum") ?? "";
  polje.value = /^\d{4}-\d{2}-\d{2}$/.test(izUrl) && !Number.isNaN(Date.parse(izUrl)) ? izUrl : danas();
  if (!polje.value) polje.value = danas();
  polje.addEventListener("change", () => { if (polje.value) primeni(polje.value, true); });
  primeni(polje.value, false);
}

// ------------------------------------------------------------------ propis: poređenje verzija

/** Razlika po rečima (LCS), isto kao razlikaPoRecima u API-ju. */
function razlikaPoRecima(a, b) {
  const x = a.split(/(\s+)/).filter(Boolean), y = b.split(/(\s+)/).filter(Boolean);
  if (x.length * y.length > 4e6) return [{ tip: "obrisano", tekst: a }, { tip: "dodato", tekst: b }];
  const dp = Array.from({ length: x.length + 1 }, () => new Uint32Array(y.length + 1));
  for (let i = x.length - 1; i >= 0; i--)
    for (let j = y.length - 1; j >= 0; j--)
      dp[i][j] = x[i] === y[j] ? dp[i + 1][j + 1] + 1 : Math.max(dp[i + 1][j], dp[i][j + 1]);
  const out = [];
  const dodaj = (tip, t) => { const z = out[out.length - 1]; if (z && z.tip === tip) z.tekst += t; else out.push({ tip, tekst: t }); };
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

function prikaziRazliku(d) {
  return d.map((x) => (x.tip === "isto" ? esc(x.tekst) : x.tip === "obrisano" ? `<del>${esc(x.tekst)}</del>` : `<ins>${esc(x.tekst)}</ins>`)).join("");
}

function uporedi(dugme) {
  const a = JSON.parse(document.getElementById("podaci-akta").textContent);
  const clan = dugme.dataset.uporedi;
  const stavovi = Object.entries(a.verzije).filter(([id]) => id === clan || id.startsWith(clan + "/"));
  const kutija = document.createElement("div");
  const sve = [...new Set(stavovi.flatMap(([, l]) => l.map((v) => v.verzija)))];
  const opcije = (izabrana) => sve.map((v) => `<option${v === izabrana ? " selected" : ""}>${esc(v)}</option>`).join("");
  kutija.innerHTML = `<div class="red mali"><label class="red">Od <select data-od>${opcije(sve[0])}</select></label>
<label class="red">do <select data-do>${opcije(sve[sve.length - 1])}</select></label></div><div data-izlaz></div>`;
  const crtaj = () => {
    const od = kutija.querySelector("[data-od]").value, doV = kutija.querySelector("[data-do]").value;
    kutija.querySelector("[data-izlaz]").innerHTML = stavovi.map(([id, l]) => {
      const x = l.find((v) => v.verzija === od), y = l.find((v) => v.verzija === doV);
      if (!x || !y) return `<p class="mali sivo">${esc(id)}: nema obe verzije.</p>`;
      return `<div class="mali sivo">${esc(id)}</div><div class="razlika">${prikaziRazliku(razlikaPoRecima(x.tekst, y.tekst))}</div>`;
    }).join("") + `<p class="mali sivo"><del>obrisano</del> · <ins>dodato</ins></p>`;
  };
  kutija.addEventListener("change", crtaj);
  dugme.replaceWith(kutija);
  crtaj();
}

// Filter tabele „Stanje baze“ (hiljade akata): po nazivu, ćirilica/latinica, sa/bez dijakritika.
function pokreniFilterAkata() {
  const polje = document.getElementById("filter-akata");
  if (!polje) return;
  const redovi = [...document.querySelectorAll("#tabela-stanja tbody tr")].map((tr) => [tr, normalizuj(tr.textContent)]);
  const broj = document.getElementById("broj-akata");
  polje.addEventListener("input", () => {
    const q = normalizuj(polje.value).trim();
    let vidljivo = 0;
    for (const [tr, t] of redovi) {
      const ok = !q || t.includes(q);
      tr.hidden = !ok;
      if (ok) vidljivo++;
    }
    if (broj) broj.textContent = String(vidljivo);
  });
}

// ------------------------------------------------------------------ start

// Sadržaj akta je na mobilnom sklopljen (inače stoji ispred teksta), na desktopu otvoren sa strane.
const sadrzajAkta = document.querySelector(".sadrzaj-akta details");
if (sadrzajAkta && matchMedia("(min-width: 1000px)").matches) sadrzajAkta.open = true;

pokreniPretragu();
pokreniCitate();
pokreniDatum();
pokreniFilterAkata();
