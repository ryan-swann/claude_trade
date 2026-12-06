#!/usr/bin/env bash
# Strategy lab on goku. Usage: scripts/goku_lab.sh night|research|shadow
#   shadow  : every 15 min, main checkout. Fetch bars (crypto + stocks) and log live-stage strategies'
#             entry signals on new bars. Never trades.
#   research: hourly, cheap model (Haiku), small budget. Batch, brief, agent (new ideas only), scope guard, quick evaluate.
#   night   : 2 AM, Sonnet, the full run: batch, brief, agent, guard, evaluate (incl. reviews of live strategies), recap.
# The batch step is plain code (no model calls): it backtests every untested file in lab/strategies/ (the
# idea backlog from docs/strategy-ideas.md lives there as code) and submits all that pass the trial screen,
# so the lab keeps testing even when the Claude agent fails (e.g. signed out on goku).
# research and night run in their own git worktree ($LAB_TREE, default ~/Projects/claude_trade_lab), so the
# loop guard only ever sees the agent's edits, never the journal files that ticks and the news watcher
# write in the main checkout during market hours. They push lab commits straight to main.
set -uo pipefail
cd "$(dirname "$0")/.."
MAIN="$(pwd)"
set -a; source "$HOME/alpaca.env"; set +a
mkdir -p logs runs
MODE="${1:-}"
PY="$MAIN/.venv/bin/python"
LOG="$MAIN/logs/lab.log"

if [ "$MODE" = "shadow" ]; then
  exec 7>/tmp/claude_trade_lab_shadow.lock
  flock -n 7 || { echo "$(date -Is) lab shadow still running" >> "$LOG"; exit 0; }
  { exec 6>/tmp/claude_trade_git.lock; flock 6; git pull -q --rebase --autostash; flock -u 6; } >> "$LOG" 2>&1 || true
  $PY -m lab fetch >> "$LOG" 2>&1
  $PY -m lab shadow-tick >> "$LOG" 2>&1
  # Signals are committed hourly to keep history small; they live in the working tree in between.
  if [ $(( 10#$(date +%M) )) -lt 15 ]; then
    exec 6>/tmp/claude_trade_git.lock; flock 6
    [ -d lablog/signals ] && git add lablog/signals
    git diff --cached --quiet || { git commit -qm "lab shadow: $(TZ=America/New_York date +%F\ %H:%M)" && git push -q; } >> "$LOG" 2>&1
    flock -u 6
  fi
  exit 0
fi

[ "$MODE" = "night" ] || [ "$MODE" = "research" ] || { echo "usage: $0 night|research|shadow"; exit 2; }
exec 7>/tmp/claude_trade_lab_research.lock
flock -n 7 || { echo "$(date -Is) lab $MODE skipped: a research run is still going" >> "$LOG"; exit 0; }

# Fresh worktree at origin/main.
TREE="${LAB_TREE:-$HOME/Projects/claude_trade_lab}"
git fetch -q origin main >> "$LOG" 2>&1
[ -e "$TREE/.git" ] || git worktree add -q -f -B lab-runner "$TREE" origin/main >> "$LOG" 2>&1
cd "$TREE" || exit 1
git checkout -q -B lab-runner origin/main && git reset -q --hard origin/main && git clean -qfd lab/strategies lablog
ln -sfn "$MAIN/.venv" .venv   # a symlink: .gitignore must say `.venv`, not `.venv/`, or the loop guard reverts it
mkdir -p runs

echo "=== $(date -Is) lab $MODE" >> "$LOG"
$PY -m lab guard >> "$LOG" 2>&1 || { echo "protected limits or logs broken; lab refuses to run" >> "$LOG"; exit 1; }
$PY -m lab batch >> "$LOG" 2>&1
$PY -m lab brief >> "$LOG" 2>&1
DATA="${LAB_DATA_DIR:-$HOME/claude_trade_data}"
ALLOW="Read(./lab/**),Read(./docs/**),Read(./journal/**),Read(./runs/lab-brief.md),Read(./LAB.md),Read(./universe.txt)"
ALLOW="$ALLOW,Write(./lab/strategies/**),Edit(./lab/strategies/**)"
ALLOW="$ALLOW,Bash(.venv/bin/python -m lab backtest:*),Bash(.venv/bin/python -m lab submit:*)"
DENY="Read(./lablog/**),Read($DATA/**),Read(~/alpaca.env),Read(./.env),Grep,Glob,WebFetch,WebSearch"
TODAY="Today is $(TZ=America/New_York date +%F) (New York)."
if [ "$MODE" = "research" ]; then
  # Hourly: a cheap model, one idea, a slice of the day's budget.
  PROMPT="$TODAY This is a SHORT HOURLY run. Every idea in docs/strategy-ideas.md is already coded and batch-tested by code
(see the brief), so INVENT ONE NEW idea that is not in that list and not in the brief's history (alternate stock and crypto
from the last run, and prefer a family the brief shows little of). Use at most 3 backtests, submit it if it passes the
trial screen, then stop. $(cat LAB.md)"
  MODEL="${LAB_HOURLY_MODEL:-claude-haiku-5-5}"; LIMIT=25m
else
  PROMPT="$TODAY $(cat LAB.md)"
  MODEL="${LAB_MODEL:-claude-sonnet-5-5}"; LIMIT=90m
fi
OUT="$(mktemp)"
T0=$(date +%s)
timeout "$LIMIT" claude -p "$PROMPT" --model "$MODEL" --allowedTools "$ALLOW" --disallowedTools "$DENY" > "$OUT" 2>&1
RC=$?
SECS=$(( $(date +%s) - T0 ))
cat "$OUT" >> "$LOG"
# Code takes over: revert anything the agent touched outside its scope, then gate and report.
$PY -m lab guard --loop >> "$LOG" 2>&1
# Log how the agent ended, so a signed-out or crashing agent shows as a WARNING in the daily lab recap.
$PY -m lab agent-status --mode "$MODE" --exit "$RC" --seconds "$SECS" --error "$(tail -n 3 "$OUT" | tr '\n' ' ' | cut -c1-200)" >> "$LOG" 2>&1
rm -f "$OUT"
# evaluate: restore parked submissions, auto-submit trial-worthy leftovers, gate them, and write
# lablog/allocations.json (read by crypto-tick and tick for lab paper orders). The night run also reviews
# live strategies (trial ones on their real paper fills) and writes the recap.
if [ "$MODE" = "night" ]; then
  $PY -m lab evaluate >> "$LOG" 2>&1
  $PY -m lab recap >> "$LOG" 2>&1
else
  $PY -m lab evaluate --quick >> "$LOG" 2>&1
fi
for p in lab/strategies lablog/research.jsonl lablog/attempts lablog/results.tsv lablog/allocations.json \
         journal/*-lab.md journal/*-lab.json; do [ -e "$p" ] && git add -A "$p"; done
git diff --cached --quiet && exit 0
git commit -qm "lab $MODE: $(TZ=America/New_York date +%F\ %H:%M)" >> "$LOG" 2>&1
for i in 1 2 3 4; do
  git pull -q --rebase origin main >> "$LOG" 2>&1 && git push -q origin HEAD:main >> "$LOG" 2>&1 && exit 0
  sleep $((i * 5))
done
echo "$(date -Is) lab $MODE: push failed, commit left on branch lab-runner in $TREE" >> "$LOG"
exit 1
