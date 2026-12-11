import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "round_level_reclaim_1h"
    hypothesis = ("Stop orders, limit orders and option strikes cluster at round price levels (1, 2 and 5 times the "
                  "power of ten at or below the price). A 1H bar that pierces such a level and closes back above it "
                  "on a green bar is a stop run that has been absorbed, and the bounce can outrun the 0.30% costs.")
    source = "new idea (not in docs/strategy-ideas.md): round-number clustering / stop-run reclaim, Narang-style reversal"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.05, 48

    def entries(self, df):
        c, o, lo = df["c"], df["o"], df["l"]
        prev = c.shift(1)
        dec = 10 ** np.floor(np.log10(prev))
        hit = pd.Series(False, index=df.index)
        for m in (1, 2, 5):
            lvl = dec * m
            hit |= (lo < lvl) & (c > lvl) & (prev >= lvl)
        return hit & (c > o)
