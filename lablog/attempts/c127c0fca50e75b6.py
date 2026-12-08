import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "low_absorption_reversal_1h"
    hypothesis = ('A 1-hour bar that sets a new 24-hour low on more than 2x its 48-hour average volume but closes in the top 30% '
                  'of its own range means resting buyers absorbed a forced sell-off at the low; price tends to follow through up.')
    source = "Wyckoff absorption / volume-price divergence; docs/strategy-ideas.md (volume and price divergence family)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 24

    def entries(self, df):
        h, l, c, v = df["h"], df["l"], df["c"], df["v"]
        new_low = l <= l.rolling(24).min()
        rng = (h - l).replace(0, np.nan)
        top_close = ((c - l) / rng) >= 0.7
        heavy = v > 2 * v.rolling(48).mean()
        cond = new_low & top_close & heavy
        return cond & ~cond.shift(1, fill_value=False)
