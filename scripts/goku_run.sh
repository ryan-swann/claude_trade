#!/usr/bin/env bash
# Runner on goku. Usage: scripts/goku_run.sh tick|premarket|review-data|crypto-tick|crypto-review|flatten
set -uo pipefail
cd "$(dirname "$0")/.."
set -a; source "$HOME/alpaca.env"; set +a
mkdir -p logs
# Stock and crypto runs have separate locks so a slow crypto pass never skips a stock tick.
# Orders are serialised separately (order_lock in agent/trader.py), and git below has its own lock.
LOCK=/tmp/claude_trade.lock
case "$1" in crypto-*) LOCK=/tmp/claude_trade_crypto.lock ;; esac
exec 9>"$LOCK"
flock -n 9 || { echo "$(date -Is) previous $1 still going" >> logs/runner.log; exit 0; }
exec 6>/tmp/claude_trade_git.lock
flock 6
git pull -q --rebase --autostash >> logs/runner.log 2>&1 || true
flock -u 6
.venv/bin/python -m agent "$@" >> "logs/$1.log" 2>&1
flock 6
# Add each path separately: one missing path would make a combined `git add` add nothing.
for p in journal premarket sentiment.json watchlist.json crypto_sentiment.json; do [ -e "$p" ] && git add "$p"; done
# Commit the heartbeats with any journal change, or every 30 minutes.
if ! git diff --cached --quiet || [ $(( 10#$(date +%M) % 30 )) -lt 2 ]; then
  for p in status.json crypto_status.json; do [ -e "$p" ] && git add "$p"; done
fi
git diff --cached --quiet || { git commit -qm "$1: $(TZ=America/New_York date +%F\ %H:%M)" && git push -q; } >> logs/runner.log 2>&1
