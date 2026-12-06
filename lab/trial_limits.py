"""Limits for the trial lane: small real paper orders for ideas that pass a basic screen.

Why this exists: the research gate in `limits.py` (deflated Sharpe >= 0.95 after every trial ever run,
plus a once-only holdout and 14 days of shadow) is the right bar for real money, but on its own it let
nothing through for a week, so the lab never traded. The trial lane runs promising ideas on the paper
account at a tiny size, and their *real fills* become the out-of-sample evidence. Graduating out of
the trial lane uses the human-owned holdout thresholds in `limits.py` (gates.holdout_gate), applied to
real forward fills instead of a replay.

Everything here is inside the human-owned caps: trial money counts toward `limits.LAB_TOTAL_CAP_PCT`,
and every lab order also goes through the crypto sleeve's hard limits (10% of equity for all crypto,
no new entries after a 1% crypto loss day). The research agent can't edit this file (the loop guard
reverts anything outside lab/strategies/).
"""
from agent import crypto

from . import limits as L

# ---- Trial screen (research window). Looser than the research gate on purpose: no deflated Sharpe,
# no holdout. It still needs a real, cost-paying, non-peeking edge that beats random timing.
TRIAL_MIN_TRADES = 50
TRIAL_MIN_MEAN = 0.001                 # +0.10% per trade after costs: a rounding-error edge isn't worth a slot
TRIAL_MIN_FOLDS_POSITIVE = 2           # of limits.WF_FOLDS
TRIAL_MAX_RANDOM_P = 0.20

# ---- Capital. Per strategy, as a fraction of equity; each position is half of that.
TRIAL_CAP_PCT = 0.005                  # halved from 1% (2026-12-06) to run twice as many ideas in the same total
POSITIONS_PER_STRATEGY = 2
MAX_IN_TRIAL = 8                       # per asset class (was 4); 8 x 0.5% = 4% of equity, inside LAB_TOTAL_CAP_PCT
LAB_MAX_POSITIONS = 8                  # all lab crypto strategies together (was 6)
LAB_DAILY_LOSS_PCT = 0.0025            # no new lab entries once lab fills lose 0.25% of equity today

# ---- Trial review (real fills, net of fees).
TRIAL_MIN_DAYS = 14                    # before it can graduate or be evicted for a better idea
TRIAL_MAX_DAYS = 120                   # retire if it hasn't graduated by then
TRIAL_DEAD_DAYS = 45                   # retire if fewer than TRIAL_DEAD_TRADES fills by then
TRIAL_DEAD_TRADES = 5
TRIAL_EARLY_TRADES = 10                # after this many fills, retire on clear losses:
TRIAL_EARLY_MAX_PSR = 0.25             #   mean < 0 and PSR below this
TRIAL_MAX_LOSS_PCT = 0.003             # retire once a strategy's trial fills lose 0.3% of equity in total

# ---- Live entries.
ENTRY_FRESH_MIN = 20                   # act on a signal only within 20 minutes of its bar closing
LIVE_HISTORY_DAYS = 150                # bars loaded for live signals (plugins may look back up to ~120 days)

assert TRIAL_CAP_PCT <= L.STAGE_CAP_PCT["paper"]
assert TRIAL_CAP_PCT * MAX_IN_TRIAL <= L.LAB_TOTAL_CAP_PCT
assert L.LAB_TOTAL_CAP_PCT <= crypto.MAX_ALLOC_PCT
assert LAB_DAILY_LOSS_PCT < crypto.MAX_DAILY_LOSS_PCT
