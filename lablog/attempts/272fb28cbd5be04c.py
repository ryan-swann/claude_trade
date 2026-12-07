import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "vol_compression_breakout_1h"
    hypothesis = ('Volatility clusters and compression precedes expansion: when the 20-hour Bollinger bandwidth sat in its lowest 10% of the past 30 days, a close above the upper band starts the expansion upward.')
    source = "Wilmott, volatility; docs/strategy-ideas.md C5"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 48

    def entries(self, df):
        c = df["c"]
        ma, sd = c.rolling(20).mean(), c.rolling(20).std()
        bw = 4 * sd / ma
        low = (bw <= bw.rolling(720).quantile(0.10)).astype(float)
        recent_low = low.shift(1).rolling(5).max() > 0
        upper = ma + 2 * sd
        return recent_low & (c > upper) & (c.shift(1) <= upper.shift(1))
