#!/usr/bin/env bash
# Strategy lab on goku. Usage: scripts/goku_lab.sh night|shadow
#   night : fetch data, brief, research agent (LAB.md), scope guard, gates, recap, commit
#   shadow: log live-stage strategies' entry signals on new bars (never trades)
set -uo pipefail
cd "$(dirname "$0")/.."
set -a; source "$HOME/alpaca.env"; set +a
mkdir -p logs runs
exec 7>/tmp/claude_trade_lab.lock
flock -n 7 || { echo "$(date -Is) lab $1 still running" >> logs/lab.log; exit 0; }
PY=.venv/bin/python
commit() {
  exec 6>/tmp/claude_trade_git.lock; flock 6
  # Only the lab's own journal files: crypto-tick commits the rest (including journal/*-lab-trades.jsonl),
  # and CI fails a "lab night/shadow" commit that touches anything else.
  for p in lab/strategies lablog journal/*-lab.md journal/*-lab.json; do [ -e "$p" ] && git add "$p"; done
  git diff --cached --quiet || { git commit -qm "lab $1: $(TZ=America/New_York date +%F\ %H:%M)" && git push -q; } >> logs/lab.log 2>&1
  flock -u 6
}
{ exec 6>/tmp/claude_trade_git.lock; flock 6; git pull -q --rebase --autostash; flock -u 6; } >> logs/lab.log 2>&1 || true

if [ "$1" = "shadow" ]; then
  $PY -m lab fetch >> logs/lab.log 2>&1
  $PY -m lab shadow-tick >> logs/lab.log 2>&1
  # Signals are committed hourly to keep history small; they live in the working tree in between.
  [ $(( 10#$(date +%M) )) -lt 15 ] && commit shadow
  exit 0
fi

echo "=== $(date -Is) lab night" >> logs/lab.log
$PY -m lab guard >> logs/lab.log 2>&1 || { echo "protected limits or logs broken; lab refuses to run" >> logs/lab.log; exit 1; }
$PY -m lab fetch >> logs/lab.log 2>&1
$PY -m lab brief >> logs/lab.log 2>&1
DATA="${LAB_DATA_DIR:-$HOME/claude_trade_data}"
ALLOW="Read(./lab/**),Read(./docs/**),Read(./journal/**),Read(./runs/lab-brief.md),Read(./LAB.md)"
ALLOW="$ALLOW,Write(./lab/strategies/**),Edit(./lab/strategies/**)"
ALLOW="$ALLOW,Bash(.venv/bin/python -m lab backtest:*),Bash(.venv/bin/python -m lab submit:*)"
DENY="Read(./lablog/**),Read($DATA/**),Read(~/alpaca.env),Read(./.env),Grep,Glob,WebFetch,WebSearch"
timeout 90m claude -p "Today is $(TZ=America/New_York date +%F) (New York). $(cat LAB.md)" \
  --model "${LAB_MODEL:-claude-sonnet-5-5}" --allowedTools "$ALLOW" --disallowedTools "$DENY" >> logs/lab.log 2>&1
# Code takes over: revert anything the agent touched outside its scope, then gate and report.
$PY -m lab guard --loop >> logs/lab.log 2>&1
# evaluate: restore parked submissions, auto-submit trial-worthy leftovers, gate, review live strategies
# (trial ones on their real paper fills), and write lablog/allocations.json for crypto-tick's lab orders.
$PY -m lab evaluate >> logs/lab.log 2>&1
$PY -m lab recap >> logs/lab.log 2>&1
commit night
