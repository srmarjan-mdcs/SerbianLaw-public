#!/usr/bin/env bash
# Ceo lokalni ciklus: indeks → lokalni D1 → test ključevi → wrangler dev → testovi.
set -euo pipefail
cd "$(dirname "$0")/.."
export NO_PROXY="localhost,127.0.0.1${NO_PROXY:+,$NO_PROXY}" no_proxy="localhost,127.0.0.1${no_proxy:+,$no_proxy}"
PORT=${PORT:-8799}

python3 skripte/izgradi_indeks.py > /dev/null
python3 skripte/vektori_lokalno.py --lazni > /dev/null
rm -rf .wrangler/state
# wrangler ne čita fajl veći od ~512 MB (ceo korpus je veći): uvoz u delovima, kao u deploy-u
for f in korpus vektori; do
  python3 skripte/pun_d1.py serbianlaw-korpus build/$f.sql --lokalno > /dev/null
done
# objava samo izmenjenih akata (skripte/izmene.py) nad pravom D1; testovi ispod rade nad njenim rezultatom
python3 skripte/proba_izmena.py
npx wrangler d1 execute serbianlaw-pristup --env lokalno --local --file sql/pristup.sql -y > /dev/null
# vektorski indeks u lokalni R2 (kao objavi.py u produkciji); testovi proveravaju da se čita odatle
R2_KLJUC=$(python3 -c "import json; print(json.load(open('build/vektori_statistika.json'))['r2_kljuc'])")
npx wrangler r2 object put "serbianlaw-vektori/$R2_KLJUC" --file build/vektori_indeks.bin --env lokalno --local > /dev/null

kljuc() { # id limit → ispisuje ključ, upisuje heš
  local izlaz; izlaz=$(node skripte/novi_kljuc.mjs "$1" "$2" test)
  local k; k=$(echo "$izlaz" | sed -n 2p | tr -d ' ')
  local sql; sql=$(echo "$izlaz" | grep -- '--local' | sed -E 's/.*--command "(.*)"$/\1/')
  npx wrangler d1 execute serbianlaw-pristup --env lokalno --local --command "$sql" > /dev/null
  echo "$k"
}
export API_KLJUC; API_KLJUC=$(kljuc test-veliki 10000)
export API_KLJUC_MALI; API_KLJUC_MALI=$(kljuc test-mali 3)

npx wrangler dev --env lokalno --port "$PORT" > /tmp/serbianlaw-dev.log 2>&1 &
DEV=$!
trap 'kill $DEV 2>/dev/null || true; pkill -f "workerd serve" 2>/dev/null || true' EXIT
for _ in $(seq 60); do curl -sf "http://localhost:$PORT/" > /dev/null && break; sleep 1; done

# Testovi proveravaju tačnost, ne brzinu diska: baza (4,7 GB) se prvo pročita u keš, jer prvi upiti sa hladnog
# diska na CI mašini prelaze vremensko ograničenje od 5 s.
find .wrangler/state -name '*.sqlite' -exec cat {} + > /dev/null

SERBIANLAW_URL="http://localhost:$PORT" npx vitest run

# Kvota ključa ne sme da troši globalni plafon: test-mali je poslao 4 zahteva
# (3 u kvoti + 1 odbijen), pa u zbiru '*' sme biti samo 3 od njega. Isto važi za
# anonimne (lokalni plafon 5): odbijeni preko plafona se ne broje.
UKUPNO=$(npx wrangler d1 execute serbianlaw-pristup --env lokalno --local --json \
  --command "SELECT (SELECT broj FROM potrosnja WHERE kljuc_id='*') - (SELECT SUM(CASE WHEN kljuc_id = '~anonimni' THEN MIN(broj, 5) ELSE broj END) FROM potrosnja WHERE kljuc_id NOT IN ('*','test-mali')) AS mali" \
  | python3 -c "import json,sys; print(json.load(sys.stdin)[0]['results'][0]['mali'])")
if [ "$UKUPNO" != "3" ]; then echo "GREŠKA: globalni brojač sadrži $UKUPNO zahteva ključa test-mali (očekivano 3)"; exit 1; fi
echo "Globalni plafon: odbijeni zahtevi preko kvote ključa se ne broje (ok)."
