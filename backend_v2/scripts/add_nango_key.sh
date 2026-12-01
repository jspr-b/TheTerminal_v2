#!/bin/sh
# Saves the Nango secret key from the clipboard into backend_v2/.env (git-ignored, owner-only).
# Usage: copy the key in the Nango dashboard, then run:  sh ~/TheTerminal_v2/backend_v2/scripts/add_nango_key.sh
# The key is never printed.
set -e
cd "$(dirname "$0")/.."
k=$(pbpaste | tr -d ' \r\n')
if [ -z "$k" ]; then echo "Clipboard is empty: copy the secret key in Nango first, then run this again."; exit 1; fi
if [ ${#k} -lt 20 ]; then echo "That doesn't look like a key (too short). Copy the secret key in Nango, then run this again."; exit 1; fi
touch .env
grep -v '^NANGO_SECRET_KEY' .env > .env.tmp || true
mv .env.tmp .env
printf '%s%s\n' 'NANGO_SECRET_KEY=' "$k" >> .env
chmod 600 .env
echo "Saved. Key length: ${#k} characters (not shown). Tell Hermes: done"
