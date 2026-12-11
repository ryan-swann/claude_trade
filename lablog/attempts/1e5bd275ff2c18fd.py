import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "band_walk_continuation_4h"
    hypothesis = ("When a coin closes above its upper 2-standard-deviation Bollinger band on three 4-hour bars in a row, "
                  "while its 50-bar mean is rising, the move is persistent demand rather than a single spike; "
                  "this band walk tends to continue, which beats the 0.30% per side costs and random entries.")
    source = "Bollinger band walk (Wilmott, trend); docs/strategy-ideas.md C6 family"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.08, 18

    def entries(self, df):
        c = df["c"]
        mean = c.rolling(20).mean()
        upper = mean + 2 * c.rolling(20).std()
        walk = (c > upper).rolling(3).sum() == 3
        rising = c.rolling(50).mean() > c.rolling(50).mean().shift(10)
        cond = walk & rising
        return cond & ~cond.shift(1, fill_value=False)
