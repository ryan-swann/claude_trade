# Strategy lab: the autonomous research loop

Every night an agent proposes a few crypto strategy ideas, codes each as a small plugin, and backtests
it. Code, not the agent and not a human, then decides whether each idea moves on. Survivors log signals
in **shadow** (no trades), then earn a small **paper** allocation, then **promotion**. Anything whose
edge fades is **retired**. Every attempt, including failures, is written to an append-only log.

Since 2026-12-03 there is a second lane, the **trial lane**, because the strict route alone let nothing
through in its first week (see "Why the trial lane" below):

```
submit ──> research gate fails, trial screen passes ──> trial (real paper orders, 0.5% cap crypto / 2% stock)
                                                          │ real fills pass the holdout thresholds (30+ fills, PSR >= 0.80, beat random)
                                                          ▼ after 14+ days
                                                        paper ──> promoted (same rules as below)
           retired <── fills lose 0.3% of equity / losing after 10 fills / <5 fills in 45 days / 120 days without graduating
```

The strict route:

```
agent proposes ──> backtest (research window) ──> submit ──> research gate ──> holdout (once) ──> shadow
                                                                │                 │                │
                                                             rejected          rejected     14+ days, 15+ trades
                                                                                                   ▼
                                     retired <── edge decays / drawdown / signal mismatch ── paper (1% cap)
                                                                                                   ▼ 30+ days, 40+ trades
                                                                                              promoted (2.5% cap)
```

## Files
| Path | What | Who may change it |
|---|---|---|
| `LAB.md` | the research agent's instructions ("research org code") | humans |
| `lab/limits.py` | the fixed evaluation protocol: windows, costs, every gate threshold, stage caps | humans, PR labelled `limits-change-approved` |
| `lab/gates.py`, `lab/guard.py` | the promotion rules and the guards | humans, same label |
| `lab/plugin.py`, `lab/engine.py`, `lab/stats.py`, `lab/loop.py` | interface, backtest engine, statistics, orchestration | humans |
| `lab/trial_limits.py`, `lab/trial_gates.py` | the trial lane's screen, sizes and retirement rules | humans |
| `agent/lab_trader.py` | paper orders for trial / paper / promoted strategies, run inside `crypto-tick` | humans |
| `lab/strategies/<name>.py` | one strategy plugin per file | the research agent (until submitted) |
| `lablog/research.jsonl` | hash-chained log of every trial, submission, holdout, stage change, violation | lab code only, append only |
| `lablog/attempts/<hash>.py` | the exact code of every version ever backtested | lab code only |
| `lablog/signals/<name>.jsonl` | live-logged shadow signals | lab code only, append only |
| `lablog/results.tsv`, `lablog/allocations.json` | readable summaries derived from the log | lab code |
| `journal/<date>-lab.md` / `.json` | the nightly summary for the daily recap | lab code |
| `journal/<date>-lab-trades.jsonl` | every lab paper order, exit (net P/L after fees) and skipped signal | `crypto-tick` |

## Schedule (goku, New York time)
- 2:00 AM: `scripts/goku_lab.sh night`: guard check, fetch bars, write the brief, run the agent with
  `LAB.md` (90 minutes max), revert anything it touched outside `lab/strategies/`, run the gates,
  write the recap, commit and push.
- Every 15 minutes: `scripts/goku_lab.sh shadow`: fetch new bars and log entry signals for strategies
  in shadow, paper or promoted. Never trades.

## The quant ideas, briefly
- **Costs first.** Every backtest pays Alpaca's 0.25% taker fee plus 0.05% slippage on both entry and
  exit. Plenty of ideas that look good before costs lose money after.
- **Random baseline.** We replay the same number of trades at random times, with the same stop,
  target and time stop, 200 times. In a rising market random entries make money too; a strategy has
  to beat 95% of those random runs to show its *timing* adds something.
- **Walk-forward folds.** The research window is cut into 4 consecutive periods. A real edge should
  make money in at least 3 of them, not only in one lucky stretch.
- **Deflated Sharpe ratio (DSR).** Sharpe is return divided by its volatility. If you try 100 useless
  strategies, the best one will still have a decent Sharpe by luck. DSR asks: is this Sharpe better than
  the best you'd expect from *N* useless tries, where N counts every version the loop has ever tested?
  So the bar rises as the loop runs. We need 95% confidence.
- **Locked holdout.** The last six months before Nov 2026 are hidden from the agent. Each strategy is
  scored on it exactly once, by code, and the agent only learns pass or fail. This stops "tune until
  the holdout looks good".
- **Lookahead probe.** We recompute a strategy's signals with the future chopped off at 40 random
  points. If any signal changes, the strategy was peeking at bars it couldn't have seen live.
- **Shadow vs replay.** In shadow the code logs signals as bars close. Later it replays the same
  period from stored data. If the two disagree, something isn't reproducible, and the strategy is
  retired.
- **PSR (probabilistic Sharpe).** The probability that the true Sharpe is above zero given the trade
  count and how lopsided the returns are. Paper needs 90% to be promoted; a live strategy whose last 30
  trades lose money with PSR under 50% is retired.

## Why this is verifiable
- The agent can only add strategy files. Anything else it edits is reverted and logged as a violation
  (in code), and CI fails any lab commit that touches other paths.
- Plugins are statically checked: no file or network access, no imports beyond math/numpy/pandas,
  so a plugin can't place orders, read the holdout, or change a limit.
- The protected values (paper endpoints, `BOUNDS`, the stock and crypto hard limits, `agent/alpaca.py`,
  `lab/limits.py`, the gates and the guard) are pinned in `lab/protected.lock.json`. CI compares every
  PR and push against the *base branch's* pin, so changing a limit and re-pinning it in the same PR
  still fails unless a human labels it. The nightly run and `lab evaluate` refuse to run while a pin
  doesn't match.
- The log is hash-chained and append-only (checked in CI), every trial stores the code hash, the data
  fingerprint, the limits hash and the git commit, and the code of every version is archived, so any
  result can be re-run and checked.
- Stages are never stored, only replayed from the log, so there's no state to tamper with.

## What we took from Karpathy's autoresearch, and what we changed
| autoresearch | here | why |
|---|---|---|
| `program.md` is the human-edited "research org code"; `prepare.py` is fixed; the agent edits one file | `LAB.md` is human-edited; `lab/limits.py` + engine + gates are fixed; the agent writes one plugin file per idea | a small, fixed scope keeps diffs reviewable and makes the evaluator trustworthy |
| fixed 5-minute training budget makes every run comparable | fixed evaluation protocol: same windows, costs, exits engine, 200 random draws | results are comparable across nights and ideas |
| one metric, `val_bpb`, decides keep or discard | one decision metric, the deflated Sharpe, plus hard pass/fail checks | a single number keeps the agent honest, but a noisy trading metric needs the multiple-testing haircut |
| `results.tsv` with keep / discard / crash per experiment | `lablog/results.tsv` derived from the hash-chained log; crashes are logged too | same readability, plus tamper evidence |
| discard = `git reset` | unsubmitted files are deleted after the night, but their code and trial count are kept | discarding must not hide how many things were tried |
| simplicity criterion | in `LAB.md`, plus a 200-line cap per plugin | fewer knobs, less overfitting |
| baseline run first | random-entry baseline on every backtest | a baseline is the yardstick for "better" |
| NEVER STOP, ~100 experiments a night | a hard budget: 12 backtests and 3 submissions a night | in trading, more tries on the same history make every winner less believable; the bar rises with each try |

## Stocks (since 2026-12-04)
Plugins can set `asset = "stock"` (5Min / 15Min regular-session IEX bars for names in universe.txt,
long or short). The engine only enters 9:35 AM to 3:30 PM ET and closes every position on the day's
last bar starting at or before 3:40 PM ET; stock costs are 0.05% per side (`lab/stock_limits.py`).
Live stock lab orders are placed by `tick` through `agent/trader.py enter` (bracket orders with the
plugin's stop and target, news filter, PDT, 200% gross and 4% daily-loss hard limits) with client ids
`agent-lab_<strategy>-<SYM>-<ts>`; the 3:48 PM flatten closes them with everything else, and
review-data writes each finished trade to `journal/<date>-lab-trades.jsonl` for the trial reviews.
Stock caps per strategy: trial 2%, paper 6%, promoted 10% of equity (two positions each), at most
20% for all lab stock strategies. Trial slots are counted per asset class (8 each since 2026-12-06; crypto trials 0.5% each).

## Schedule (since 2026-12-04)
- 2:00 AM: `goku_lab.sh night` (Sonnet, 90 minutes, full evaluate with live reviews, recap).
- Every hour at :30: `goku_lab.sh research` (Haiku, 25 minutes, one NEW idea not already in
  `docs/strategy-ideas.md`, up to 3 backtests, quick evaluate so a good idea is trading within the hour).
- Every run starts with `python -m lab batch` (plain code, no model): it backtests every untested file in
  `lab/strategies/` and submits each that passes the trial screen. The whole `docs/strategy-ideas.md` backlog
  lives there as code, so adding an idea = adding a row and its file. Untested files and screen-passers that
  missed the day's quota are kept for the next run instead of being discarded.
- After the agent, `python -m lab agent-status` logs its exit code and run time; the daily recap warns when
  runs fail (e.g. Claude Code signed out on goku), while the batch and the evaluator keep working without it.
- Both run in their own git worktree (`~/Projects/claude_trade_lab`) and push lab commits to main, so the
  loop guard never sees the journal files that ticks and the news watcher write in the main checkout.
- Every 15 minutes: `goku_lab.sh shadow` in the main checkout fetches crypto and stock bars and logs
  signals. All research runs share the daily budget in `lab/limits.py` (96 backtests, 30 submissions since 2026-12-06).

## Why the trial lane
In its first week (Nov 29 to Dec 3) the lab tried 10 versions and nothing went live:
1. **A bug killed the only winner.** `selloff_reversal_1h` passed the research gate on Nov 29 (DSR 0.99).
   Submitting left the new file in `lab/strategies/`, the loop guard treats an edited *submitted*
   strategy as out of scope, so it deleted the file, and the evaluator rejected it for "no strategy
   file". Fix: `submit` now parks the file (it is archived by hash) and `evaluate` restores it after the
   guard. The idea is re-seeded as `lab/strategies/selloff_reversal_trial_1h.py`.
2. **The bar only rose.** Every rebuild of that idea counted as a new trial, so the deflated-Sharpe bar
   rose past it (DSR 0.5 to 0.7 for versions with +0.6% to +0.8% per trade, 3 of 4 folds positive and
   random-entry p = 0.005). The strict route is right for real money, but on its own it meant nothing
   was ever tested forward.
3. **Nothing ever traded.** Even a strategy that cleared every gate would have spent 14+ days in
   shadow and then been "paper" on simulated trades only (`live_orders: false`).
4. **The agent was told to stop early.** It used 1 to 3 of its 12 backtests a night, all on one idea.

What changed: the trial lane (real paper fills are the out-of-sample test, and graduating uses the
human-owned holdout thresholds), lab orders wired into `crypto-tick` for trial, paper and promoted
strategies, an evaluator backstop that auto-submits trial-worthy files the agent left behind, a
"STUCK" warning in the recap after 2 idle nights, and `LAB.md` targets (6+ backtests, 2+ idea families).

Checked on the 1-minute history in the project files (resampled to 15 minutes, same numbers as the
log): 7 of the 10 versions tried so far pass the trial screen (all from the selloff-rebound family),
and the 3 trend/momentum ones fail it on costs. The holdout window was not looked at.

## Safety (carries over to real money)
- Lab orders go through the same paper-locked client. Every lab order counts toward the crypto
  sleeve's hard 10% cap and its 1% daily loss stop (lab fills included); the lab also stops new entries
  at a 0.25% lab loss day, holds at most 6 positions, and all lab caps sit inside `LAB_TOTAL_CAP_PCT` (5%).
- One owner per coin: the lab never buys a coin that is held or has open orders, and the sleeve
  ignores lab-owned coins, so every fill is attributable to one strategy.
- A strategy trades only while its file hashes to the approved version; a retired strategy's
  positions are closed on the next tick.
- Kill switches: `"lab_orders_enabled": false` in `params.json` stops new lab entries (exits still run);
  `scripts/goku_run.sh crypto-flatten` closes everything.

## Not yet wired
- **Paper/promoted reviews on real fills.** Trial strategies are judged on real fills; the paper and
  promoted stages still use simulated forward trades for their promotion and retirement checks.
- **Shared backtest harness.** `lab/engine.py` is a small reference engine with conservative fills.
  When the backtest harness lands it can replace `engine.run` behind the same trade fields.
