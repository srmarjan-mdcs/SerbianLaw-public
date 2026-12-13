// Prolazne greške D1 i ponavljanje upita.
//
// D1 je jedna SQLite baza iza jednog Durable Objecta: upiti iz svih izolata čekaju u
// istom redu. Kad red predugo čeka (npr. više hladnih izolata istovremeno učitava
// vektorski indeks), D1 odbija upit sa „D1 DB is overloaded“. Takve greške su
// prolazne i vredi ih ponoviti posle kratke pauze; ostale (SQL, šema) ne.
// https://developers.cloudflare.com/d1/observability/debug-d1/#error-list

const PROLAZNE = [
  "overloaded",                       // D1 DB is overloaded. Requests queued for too long / Too many requests queued.
  "network connection lost",
  "exceeded timeout",                 // storage operation exceeded timeout which caused object to be reset
  "object to be reset",               // Internal error in D1 DB storage caused object to be reset
  "code was updated",                 // D1 DB reset because its code was updated
  "durable object reset",
  "internal error",
];

export function jeProlaznaGreska(e: unknown): boolean {
  const s = String((e as Error)?.message ?? e).toLowerCase();
  return PROLAZNE.some((p) => s.includes(p));
}

export function jePreopterecenje(e: unknown): boolean {
  return String((e as Error)?.message ?? e).toLowerCase().includes("overloaded");
}

const spavaj = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** Ponavlja `fn` kod prolaznih grešaka D1 (najviše `pokusaja` puta, eksponencijalna pauza sa šumom). */
export async function sPonavljanjem<T>(fn: () => Promise<T>, pokusaja = 4, pocetnaPauzaMs = 150): Promise<T> {
  for (let i = 1; ; i++) {
    try {
      return await fn();
    } catch (e) {
      if (i >= pokusaja || !jeProlaznaGreska(e)) throw e;
      const pauza = pocetnaPauzaMs * 2 ** (i - 1) * (0.5 + Math.random());
      console.warn(JSON.stringify({ dogadjaj: "d1_ponavljanje", pokusaj: i, pauza_ms: Math.round(pauza), greska: String((e as Error)?.message ?? e) }));
      await spavaj(pauza);
    }
  }
}
