"""Hard limits for the strategy lab (the autonomous research loop).

The loop must never edit this file. `lab/guard.py` reverts any loop edit outside `lab/strategies/`,
and CI (`.github/workflows/lab-guard.yml`) fails if these values change without a human-approved PR.
Everything here can only make the lab stricter than the live crypto sleeve, never looser.
"""
from agent import crypto

# ---- What a strategy may trade (a subset of the live crypto sleeve, long only).
SYMBOLS = tuple(crypto.DEFAULTS["crypto_symbols"])
TIMEFRAMES = {"15Min": 15, "1Hour": 60, "4Hour": 240}   # minutes per bar; coarser bars are resampled from 15Min

# ---- Costs. The taker fee is the live sleeve's; slippage is extra, per side.
FEE_PER_SIDE = crypto.TAKER_FEE
SLIPPAGE_PER_SIDE = 0.0005
COST_PER_SIDE = FEE_PER_SIDE + SLIPPAGE_PER_SIDE

# ---- Data windows (UTC dates). Backtests the agent can run see only [RESEARCH_START, HOLDOUT_START).
# The holdout [HOLDOUT_START, HOLDOUT_END) is evaluated by code, once per strategy, never shown in detail
# to the agent. Bars after HOLDOUT_END are forward data: they only feed shadow and paper evaluation.
RESEARCH_START = "2022-01-01"
HOLDOUT_START = "2026-05-01"
HOLDOUT_END = "2026-11-01"
HOLDOUT_BUDGET = 40            # total holdout evaluations before the window is "spent" and must be rolled

# ---- Nightly budget for the proposing agent.
MAX_NEW_PER_NIGHT = 30         # strategies submitted per day (all runs + the backlog batch; 3 -> 8 on 2026-12-04, 8 -> 30 on 2026-12-06 so the whole idea backlog can be batch-tested at once)
MAX_BACKTESTS_PER_NIGHT = 96   # research backtests per day, batch + hourly + nightly runs together (every one is a counted trial; 12 -> 48 on 2026-12-04, 48 -> 96 on 2026-12-06)
MAX_HOLDOUT_PER_NIGHT = 2
MAX_STRATEGY_LINES = 200

# ---- Research gate (in-sample, walk-forward).
WF_FOLDS = 4
MIN_FOLDS_POSITIVE = 3
MIN_RESEARCH_TRADES = 100
RANDOM_DRAWS = 200
MAX_RANDOM_P = 0.05            # must beat random entries with the same exits at 5%
MIN_DSR = 0.95                 # deflated Sharpe probability, counting every trial ever run
LOOKAHEAD_PROBES = 40          # truncation probes that must give the same signals

# ---- Holdout gate (once per strategy).
MIN_HOLDOUT_TRADES = 30
MIN_HOLDOUT_PSR = 0.80
MAX_HOLDOUT_RANDOM_P = 0.10

# ---- Forward stages.
SHADOW_MIN_DAYS = 14
SHADOW_MIN_TRADES = 15
SHADOW_MAX_DAYS = 90           # retired if it can't gather enough trades by then
MIN_SIGNAL_MATCH = 0.90        # live-logged signals vs replayed signals (catches lookahead)
PAPER_MIN_DAYS = 30
PAPER_MIN_TRADES = 40
PAPER_MIN_PSR = 0.90
RETIRE_WINDOW = 30             # trades in the rolling decay check
RETIRE_MAX_PSR = 0.50          # retire if the rolling window loses money and PSR falls below this
RETIRE_DD_MULT = 2.0           # retire if forward drawdown exceeds 2x the research drawdown

# ---- Capital per stage, as a fraction of account equity. All inside the crypto sleeve's 10% cap.
STAGE_CAP_PCT = {"shadow": 0.0, "paper": 0.01, "promoted": 0.025}
MAX_IN_STAGE = {"shadow": 6, "paper": 3, "promoted": 3}
LAB_TOTAL_CAP_PCT = 0.05

assert LAB_TOTAL_CAP_PCT <= crypto.MAX_ALLOC_PCT
assert all(v <= LAB_TOTAL_CAP_PCT for v in STAGE_CAP_PCT.values())
assert set(SYMBOLS) <= set(crypto.DEFAULTS["crypto_symbols"])
