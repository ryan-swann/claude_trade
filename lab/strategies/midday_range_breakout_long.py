import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "midday_range_breakout_long"
    hypothesis = ('Lunch-hour ranges (11:30-1:30) compress as volume dries up; an afternoon close above that range carries as volume returns. Fixed 1% stop and 2% target stand in for range-based exits.')
    source = "trading folklore; docs/strategy-ideas.md S12"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 24

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        mid = (hm >= 690) & (hm < 810)
        rh = df["h"].where(mid).groupby(day).cummax().groupby(day).ffill()
        rl = df["l"].where(mid).groupby(day).cummin().groupby(day).ffill()
        c, prev_c = df["c"], df["c"].groupby(day).shift(1)
        return (hm >= 810) & (c > rh) & (prev_c <= rh)
