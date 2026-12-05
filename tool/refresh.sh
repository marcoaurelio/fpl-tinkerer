#!/usr/bin/env bash
# Add one finished gameweek G and rebuild index.html.
# Usage (from the repo root): bash tool/refresh.sh G
# Needs incoming/{E}_picks_G.json for all 17 managers (saved from the FPL API).
# Stops with a non-zero exit, before touching index.html, if anything is off.
set -euo pipefail
G="$1"
cd "$(dirname "$0")/.."
python3 -I tool/ingest.py "$G"
URL="https://raw.githubusercontent.com/olbauday/FPL-Elo-Insights/main/data/2026-2027/By%20Gameweek/GW${G}/player_gameweek_stats.csv"
mkdir -p incoming
curl -sfL --retry 3 "$URL" -o "incoming/gw${G}.csv" || { echo "STOP player points for GW${G} not published yet"; exit 4; }
head -1 "incoming/gw${G}.csv" | grep -q 'total_points' || { echo "STOP player points file for GW${G} looks wrong"; exit 4; }
mv "incoming/gw${G}.csv" "elo/gw${G}.csv"
OUT=$(python3 -I tool/analyze.py "$G")
echo "$OUT" | head -1
echo "$OUT" | head -1 | grep -qx 'problems: 0' || { echo "$OUT" | head -20; echo "STOP scores don't match FPL yet (player points may still be provisional); try again later"; exit 5; }
python3 -I tool/build.py
SMOKE=$(node tool/smoke.js tool/fpl-tinkerer.html 640)
echo "$SMOKE" | head -3
echo "$SMOKE" | grep -q "bad \[\]" || { echo "STOP page render check failed"; exit 6; }
grep -q "\"current\": ${G}," tool/fpl-tinkerer.html || { echo "STOP built page is not at GW${G}"; exit 6; }
cp tool/fpl-tinkerer.html index.html
echo "OK index.html now scored through GW${G}"
