import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "flat_band_reversion_4h"
    hypothesis = ('In a flat, choppy regime (14-bar efficiency ratio below 0.2) a 4-hour close that pierces the lower 2.5 '
                  'standard deviation Bollinger band and closes green is a liquidation-driven overshoot with no trend behind it, '
                  'so price tends to revert toward the mean; the 4% target clears the round-trip cost.')
    source = "Wilmott, volatility; docs/strategy-ideas.md C5 (Bollinger) and the flat-regime oscillator family"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.04, 18

    def entries(self, df):
        c = df["c"]
        mid = c.rolling(20).mean()
        lower = mid - 2.5 * c.rolling(20).std()
        net = (c - c.shift(14)).abs()
        path = c.diff().abs().rolling(14).sum()
        er = net / path.replace(0, np.nan)
        flat = er < 0.2
        return (c < lower) & (c > df["o"]) & flat
