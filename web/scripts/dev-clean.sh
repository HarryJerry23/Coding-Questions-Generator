#!/usr/bin/env bash
# Start ONE clean dev server:
#   1. free port 3000 + kill any stray next-server instances
#   2. remove the .next build cache (fixes vendor-chunk / _document 500s after a build)
#   3. start `next dev`
#
# Safe self-match: this script's own command line is "bash scripts/dev-clean.sh" — it does NOT
# contain the string "next-server", so `pkill -f next-server` below won't kill this process.
set -u

echo "› freeing port 3000 + stopping stray dev servers…"
command -v fuser >/dev/null 2>&1 && fuser -k 3000/tcp 2>/dev/null || true
pkill -9 -f "next-server" 2>/dev/null || true
pkill -9 -f "node_modules/.bin/next dev" 2>/dev/null || true
sleep 1

echo "› clearing .next cache…"
rm -rf .next

echo "› starting next dev…"
exec next dev
