import numpy as np
import pandas as pd

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "round_number_support_reclaim_long"
    hypothesis = ("Limit and stop orders cluster at round prices (half-steps of $5 or $50 for these names), so a "
                  "round level acts as support on its first test. A 15Min bar that dips to such a level and "
                  "closes back above it by 0.3% on a green bar shows buyers defending that price, and a 1% target "
                  "can be reached before the level gives way. Round-number anchoring is a behavioural effect, "
                  "not news, so it should persist.")
    source = "own idea: round-number anchoring (order clustering at round prices)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 8

    def entries(self, df):
        c, o, lo = df["c"], df["o"], df["l"]
        step = 10 ** np.floor(np.log10(c)) * 0.5
        lvl = np.floor(c / step) * step
        ix = df.index.tz_convert("America/New_York")
        midday = pd.Series((ix.hour >= 10) & (ix.hour < 15), index=df.index)
        test = (lo <= lvl * 1.001) & (lo >= lvl * 0.99)
        reclaim = c >= lvl * 1.003
        return midday & test & reclaim & (c > o)
