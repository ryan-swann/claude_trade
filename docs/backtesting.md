# Backtesting (`backtest/`)

Offline tests of crypto strategies on Alpaca's own history, built so that a result can be checked
and reproduced by anyone, human or agent.

## Pieces
| File | What it does |
|---|---|
| `backtest/data.py` | Downloads 1-minute crypto bars (no API key needed) into a Parquet cache, one file per coin per month, plus monthly samples of Alpaca's bid/ask spread. `manifest` hashes the cache so a result names the exact data it used. |
| `backtest/replay.py` | Faithful replay of the live sleeve: calls `agent/crypto.py`'s own `features`, `signal`, `exit_reason`, `size_crypto` every 5 minutes on the 15-minute bars live would have seen (newest bar still forming), with the resting stop-limit filled minute by minute and every portfolio rule (2 coins, 6 entries a day, cooldown, 10% cap, 1% daily loss stop, spread filter). |
| `backtest/candidates.py` | Candidate strategies in the strategy lab's plugin format (`lab/plugin.py`), each with a small parameter grid. |
| `backtest/research.py` | Costs, walk-forward, random-entry baseline, one-time holdout, lookahead probe. |
| `backtest/gate.py` | Out-of-sample gate for the daily reviewer's crypto setting changes (run by `scripts/goku_agent.sh` after `REVIEW.md`, and on PRs). |
| `backtest/verify.py` | Checks the replay against the live crypto journal: every live buy should be a replay signal. |
| `.github/workflows/backtest.yml` | PRs that touch strategy code: replay this branch and the base branch on the last year, run the gate, comment the numbers. Nightly: full replay + candidate study as an artifact. |

```
python -m backtest.data download            # ~700 MB for 8 coins since 2021, 2-3 minutes
python -m backtest.data spreads
python -m backtest live                     # live sleeve, research window, low/base/high costs
python -m backtest candidates --costs zero,base --max-spread 0.003
python -m backtest gate --base git:HEAD~1 --new params.json
```
The cache goes to `$BACKTEST_DATA_DIR`, else `/mnt/project-files/data`, else `./data` (gitignored).

## Windows
- **Research** 2021-01-03 to 2026-05-01: look, tune, compare.
- **Holdout** 2026-05-01 to 2026-11-01 (the strategy lab's window, `lab/limits.py`): each candidate's
  final pick is scored here once. Nothing is tuned on it. The nightly run skips it.
- **Forward** from 2026-11-01: monitoring only.

## Costs
Alpaca charges 0.15% maker / 0.25% taker per side at our volume, and its crypto book is thin: the quoted
spread (ask minus bid) runs about 0.1% on BTC and ETH and 0.2% to 0.8% on the other coins. Buying at
the ask and selling at the bid pays the full spread once per round trip.

| scenario | fee per side | spread | extra slippage per side |
|---|---|---|---|
| zero (gross edge, before costs) | 0 | 0 | 0 |
| low | 0.15% | sampled | 0 |
| base | 0.25% | sampled | 0.05% |
| high | 0.25% | 2x sampled | 0.15% |

## Concepts and metrics
- **Avg net per trade**: average return of one trade after all costs. The single most telling number:
  it has to clear zero by a margin that survives the high-cost scenario.
- **Win rate**: share of trades that made money. Meaningless alone: a 2% stop with a 4% target only needs
  34% to break even before costs.
- **Profit factor (PF)**: money won on winners / money lost on losers. Above 1 makes money.
- **P/L (% of equity)**: the sum of trade P/L with each trade sized at 5% of a $100k account, not
  compounded. **Max drawdown**: the worst peak-to-trough fall of that running P/L.
- **Sharpe**: average daily P/L / its standard deviation, times sqrt(365). Above 1 is decent, negative
  means it loses money on average.
- **Random-entry baseline**: the same coins, the same number of trades and the same exits, but entering on
  random bars, 100 to 200 times. In a rising market random entries make money too; a strategy shows
  timing skill only if it beats them. **p** is the share of random runs that did at least as well; below
  0.05 is the usual bar.
- **Walk-forward**: pick the best settings using only data before a test window, score that window, slide
  forward, repeat (9 half-year windows here). The stitched test windows are an honest estimate of what
  tuning would have earned, because no test trade was seen when the settings were picked.
- **Plateau**: the whole parameter grid on the research window. A real edge shows as a broad region of
  good values; one good cell among bad neighbours is luck.
- **Deflated Sharpe (DSR)**: the probability the best variant's Sharpe is real after counting how many
  variants were tried (from `lab/stats.py`).
- **Lookahead probe**: recompute signals on history cut at random points; any change means the strategy
  peeked at future bars.

## What can't be backtested honestly
Claude's news calls. A model scoring a 2024 headline may already know what the coin did next, so a
backtest of the news path would look better than it can be. Only headlines after the scoring model's
training cutoff are fair; otherwise, log news scores going forward and evaluate them later. The replay
runs with news off.
