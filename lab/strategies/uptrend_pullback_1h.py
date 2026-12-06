import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "uptrend_pullback_1h"
    hypothesis = ('In an uptrend (price above its 90-day mean) a 3-day fall of more than 2 standard deviations is a pullback that dip buyers absorb; the 1-hour version with a tighter 4% stop follows up the promising 4-hour test of 12-04.')
    source = "Narang; docs/strategy-ideas.md C2"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.06, 72

    def entries(self, df):
        c = df["c"]
        trend = c > c.rolling(2160).mean()
        sd3 = c.pct_change().rolling(2160).std() * 72 ** 0.5
        cond = trend & (c.pct_change(72) < -2 * sd3)
        return cond & ~cond.shift(1, fill_value=False)
