#!/bin/sh
# Local demo without any keys: temporary Postgres with made-up data, then the API on :8000.
# Writes the demo login to frontend/.env.development.local (read only by `next dev`). Removed when stopped.
set -eu
cd "$(dirname "$0")/.."
BIN="$(.venv/bin/python -c 'import pgserver,pathlib; print(pathlib.Path(pgserver.__file__).parent / "pginstall/bin")')"
# A demo stopped abruptly leaves its database behind (1-2 GB each): remove any whose Postgres is no longer running.
for old in /tmp/terminal-demo.*; do
  [ -d "$old" ] || continue
  pgrep -f "postgres -D $old/data" >/dev/null 2>&1 || rm -rf "$old"
done
DIR="$(mktemp -d /tmp/terminal-demo.XXXXXX)"
PORT=54332
"$BIN/initdb" -D "$DIR/data" -U postgres --auth=trust >/dev/null
# Throwaway database: keep write-ahead logs small (the disk on the dev Mac is nearly full).
"$BIN/pg_ctl" -D "$DIR/data" -o "-p $PORT -k $DIR -c listen_addresses=127.0.0.1 -c wal_level=minimal -c max_wal_senders=0 -c max_wal_size=256MB -c fsync=off" -l "$DIR/log" -w start >/dev/null
trap '"$BIN/pg_ctl" -D "$DIR/data" -m fast stop >/dev/null; rm -rf "$DIR"' EXIT
"$BIN/psql" -q -h 127.0.0.1 -p "$PORT" -U postgres -d postgres -c "create database terminal_demo"
cat db/test_bootstrap.sql db/migrations/*.sql | "$BIN/psql" -q -h 127.0.0.1 -p "$PORT" -U postgres -d terminal_demo -v ON_ERROR_STOP=1
export DATABASE_URL="postgresql://postgres@127.0.0.1:$PORT/terminal_demo"
export SUPABASE_JWT_SECRET="local-demo-only-secret-at-least-32-bytes-long"
TOKEN="$(.venv/bin/python scripts/demo_seed.py)"
DEV_MERCHANT=00000000-0000-0000-0000-000000000001
if [ "${DEMO_DATA:-}" = "uci" ]; then
  # Real UK online shop (UCI Online Retail II, CC BY 4.0), labelled as such; the demo user can open it.
  .venv/bin/python scripts/uci_load.py
  "$BIN/psql" -q -h 127.0.0.1 -p "$PORT" -U postgres -d terminal_demo -c \
    "insert into merchant_users (merchant_id, user_id) values ('00000000-0000-0000-0000-000000000003', '00000000-0000-0000-0000-000000000002')"
  DEV_MERCHANT=00000000-0000-0000-0000-000000000003
fi
# The owner's Shopify test store, through Nango and the real importer (only when a Nango key is in .env)
if grep -q '^NANGO_SECRET_KEY=' .env 2>/dev/null; then .venv/bin/python scripts/nango_test_store.py || echo "Shopify test store: import skipped"; fi
ENVF=../frontend/.env.development.local
touch "$ENVF"
grep -v -e '^NEXT_PUBLIC_DEV_TOKEN=' -e '^NEXT_PUBLIC_DEV_MERCHANT=' -e '^NEXT_PUBLIC_SHOW_UNTESTED=' "$ENVF" > "$ENVF.tmp" || true
# SHOW_UNTESTED: local dev may show sell-out risk before its backtest; production builds never set it.
printf 'NEXT_PUBLIC_DEV_TOKEN=%s\nNEXT_PUBLIC_DEV_MERCHANT=%s\nNEXT_PUBLIC_SHOW_UNTESTED=1\n' "$TOKEN" "$DEV_MERCHANT" >> "$ENVF.tmp"
mv "$ENVF.tmp" "$ENVF"
if [ "${DEMO_DATA:-}" = "uci" ]; then echo "Demo data ready: UCI Online Retail II (real UK shop). Start the app: cd frontend && npm run dev"; else echo "Demo data ready (made-up). Start the app: cd frontend && npm run dev"; fi
# Only the DB and JWT settings above: keys in .env (Nango, NVIDIA, GPU) still apply if present.
# People page: Kumo customer questions have not run yet; locally they show a marked sample (production never sets this).
export PEOPLE_SAMPLE_KUMO=1
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
