-- Baza serbianlaw-pristup: API ključevi i dnevna potrošnja.
-- Ne briše se pri ponovnoj izgradnji indeksa korpusa.
CREATE TABLE IF NOT EXISTS kljucevi (
  id TEXT PRIMARY KEY,              -- kratka oznaka, npr. "srdjan-laptop"
  hash TEXT NOT NULL UNIQUE,        -- SHA-256 (hex) samog ključa; ključ se ne čuva
  opis TEXT,
  dnevni_limit INTEGER NOT NULL DEFAULT 1000,
  aktivan INTEGER NOT NULL DEFAULT 1,
  napravljen TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Brojač zahteva po danu (UTC) i ključu; kljuc_id '*' je zbir za ceo server.
CREATE TABLE IF NOT EXISTS potrosnja (
  dan TEXT NOT NULL,
  kljuc_id TEXT NOT NULL,
  broj INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (dan, kljuc_id)
);
