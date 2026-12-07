import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "flat_range_zscore_1h"
    hypothesis = ("When a coin is in a flat regime (14-day efficiency ratio below 0.2, so it zig-zags without trending), a 1-hour "
                  "close more than 2 standard deviations below its 48-hour mean is an overshoot that reverts inside the range.")
    source = "Wilmott, range and oscillator reversion; docs/strategy-ideas.md crypto families"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.03, 24

    def entries(self, df):
        c = df["c"]
        net = (c - c.shift(336)).abs()
        path = c.diff().abs().rolling(336).sum()
        flat = (net / path) < 0.2
        mean = c.rolling(48).mean()
        sd = c.rolling(48).std()
        cond = flat & (c < mean - 2 * sd)
        return cond & ~cond.shift(1, fill_value=False)
