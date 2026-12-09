import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "vwap24_dip_green_1h"
    hypothesis = ('In an uptrend (close above its 480-bar mean, about 20 days), a 1-hour bar that closes more than 2% below its 24-hour volume-weighted average price is a dip where recent buyers are underwater; a green bar after it shows sellers exhausted, and price tends to return toward the volume-weighted cost basis of the day.')
    source = "Narang, mean reversion; rolling-VWAP anchor is new (no crypto VWAP idea in docs/strategy-ideas.md)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.025, 0.04, 24

    def entries(self, df):
        c, o, v = df["c"], df["o"], df["v"]
        vwap = (c * v).rolling(24).sum() / v.rolling(24).sum()
        trend = c > c.rolling(480).mean()
        dip = c < vwap * 0.98
        green = c > o
        cond = trend & dip & green
        return cond & ~cond.shift(1, fill_value=False)
