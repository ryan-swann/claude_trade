# Strategy lab: the autonomous research loop

Every night an agent proposes a few crypto strategy ideas, codes each as a small plugin, and backtests
it. Code, not the agent and not a human, then decides whether each idea moves on. Survivors log signals
in **shadow** (no trades), then earn a small **paper** allocation, then **promotion**. Anything whose
edge fades is **retired**. Every attempt, including failures, is written to an append-only log.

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
| `lab/strategies/<name>.py` | one strategy plugin per file | the research agent (until submitted) |
| `lablog/research.jsonl` | hash-chained log of every trial, submission, holdout, stage change, violation | lab code only, append only |
| `lablog/attempts/<hash>.py` | the exact code of every version ever backtested | lab code only |
| `lablog/signals/<name>.jsonl` | live-logged shadow signals | lab code only, append only |
| `lablog/results.tsv`, `lablog/allocations.json` | readable summaries derived from the log | lab code |
| `journal/<date>-lab.md` / `.json` | the nightly summary for the daily recap | lab code |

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

## Not yet wired
- **Paper orders.** `lablog/allocations.json` already gives each paper/promoted strategy its cap
  (`live_orders: false`). Until `agent/crypto.py` reads it (a follow-up, after the live crypto sleeve
  settles), the paper and promoted stages are scored on simulated forward trades, not real fills.
- **Shared backtest harness.** `lab/engine.py` is a small reference engine with conservative fills.
  When the backtest harness lands it can replace `engine.run` behind the same trade fields.
