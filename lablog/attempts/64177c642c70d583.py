import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "trend_filter_breakout"
    hypothesis = ('Breakouts to a 50-bar (about 8-day) high carry when the long trend is up: the 200-bar EMA rising over the last day is the trend filter the failed weekly_high_trend lacked.')
    source = "trend following; docs/strategy-ideas.md C6"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.1, 18

    def entries(self, df):
        c = df["c"]
        ema = c.ewm(span=200, adjust=False).mean()
        hi = df["h"].shift(1).rolling(50).max()
        brk = (c > hi) & (c.shift(1) <= hi.shift(1))
        return brk & (ema > ema.shift(6))
