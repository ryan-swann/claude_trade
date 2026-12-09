import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "range_floor_bounce_1h"
    hypothesis = ('In a flat crypto range (the prior 96 hours span under 6% high to low) a green hour that closes in the bottom 10% of that range is a floor that buyers defend, so a 3% target can be reached before a 2% stop often enough to clear 0.6% round-trip costs.')
    source = "range / oscillator reversion inside a flat regime (docs/strategy-ideas.md family); new angle: range-position floor, not an oscillator"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.03, 24

    def entries(self, df):
        hi = df["h"].shift(1).rolling(96).max()
        lo = df["l"].shift(1).rolling(96).min()
        span = (hi - lo) / lo
        pos = (df["c"] - lo) / (hi - lo)
        flat = span < 0.06
        green = df["c"] > df["o"]
        return flat & green & (pos <= 0.10)
