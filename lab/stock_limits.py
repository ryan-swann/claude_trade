"""Limits for stock strategies in the lab: intraday only, flat by the close, inside the stock hard limits.

Stock plugins trade the large, liquid names in universe.txt on 5- or 15-minute IEX bars, long or short.
Every position is closed by the end of the session (the live stock flatten at ~3:48 PM ET closes lab
positions too), so the engine forces an exit on the last bar starting at or before 3:40 PM ET and only
allows entries between 9:35 AM and 3:30 PM ET (the live entry cutoff in agent/config.py).

Live lab stock orders go through agent/trader.py `enter` (bracket orders, news filter, PDT, 200% gross
exposure and 4% daily loss hard limits), sized by the caps below. The research agent can't edit this file.
"""
from agent import config

from . import limits as L
from . import trial_limits as T

STOCK_TIMEFRAMES = {"5Min": 5, "15Min": 15}
BASE_TF = "5Min"
MAX_STOCK_SYMBOLS = 40                  # per plugin: keeps live signal checks inside the 2-minute tick


def universe():
    syms = []
    for line in config.UNIVERSE_FILE.read_text().splitlines():
        if not line.strip().startswith("#"):
            syms.extend(line.split())
    return tuple(syms)


STOCK_SYMBOLS = universe()
DEFAULT_STOCK_SYMBOLS = STOCK_SYMBOLS[:30]   # the 30 largest names (universe.txt is in size order)

# Costs: no commission at Alpaca; half the spread plus slippage on these names, per side.
STOCK_COST_PER_SIDE = 0.0005

# Session (New York time).
ENTRY_START = (9, 35)
ENTRY_END = (15, 30)                    # agent/config.py NO_NEW_ENTRIES_BEFORE_CLOSE_MIN
LAST_EXIT_BAR = (15, 40)                # exit at the close of the last bar starting at or before this

# Capital per strategy as a fraction of equity (each position is half). The stock sleeve trades 20%
# positions, so these are small next to it; all lab stock strategies together at most 20%.
STOCK_STAGE_CAP_PCT = {"shadow": 0.0, "trial": 0.02, "paper": 0.06, "promoted": 0.10}   # trial 4% -> 2% (2026-12-06): 8 trial slots x 2% = 16%
STOCK_LAB_TOTAL_CAP_PCT = 0.20
STOCK_POSITIONS_PER_STRATEGY = 2
STOCK_LAB_MAX_ENTRIES_PER_DAY = 10

assert STOCK_LAB_TOTAL_CAP_PCT <= config.MAX_GROSS_EXPOSURE
assert set(STOCK_SYMBOLS) and L.MIN_RESEARCH_TRADES > 0
assert STOCK_STAGE_CAP_PCT["trial"] * T.MAX_IN_TRIAL <= STOCK_LAB_TOTAL_CAP_PCT
