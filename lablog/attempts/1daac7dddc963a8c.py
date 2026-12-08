import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "flat_stoch_reversion_4h"
    hypothesis = ('In a flat, choppy regime (14-day efficiency ratio below 0.2, so price swings inside a range without trending) '
                  'a 4-hour Stochastic %K(14) that crosses back above 20 marks the end of a range swing; buying it captures the next leg up '
                  'of the range, a swing the trend-following ideas cannot see.')
    source = "Wilmott, oscillators in range markets; docs/strategy-ideas.md idea family: range or oscillator reversion inside a flat regime"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.06, 18

    def entries(self, df):
        c = df["c"]
        net = (c - c.shift(84)).abs()
        path = c.diff().abs().rolling(84).sum()
        flat = (net / path) < 0.2
        ll = df["l"].rolling(14).min()
        hh = df["h"].rolling(14).max()
        k = 100 * (c - ll) / (hh - ll).replace(0, np.nan)
        cross_up = (k > 20) & (k.shift(1) <= 20)
        return flat & cross_up
