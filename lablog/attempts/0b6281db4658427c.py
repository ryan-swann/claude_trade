import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "gap_and_go"
    hypothesis = ('The opposite of a gap fade: gaps up of more than 2% that then break the first 30-minute high carry news-driven demand that keeps trending through the day.')
    source = "trading folklore, ORB family; docs/strategy-ideas.md S5"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.015, 0.03, 72

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        closes = df["c"].groupby(day).last()
        prev_close = day.map(closes.shift(1))
        day_open = df["o"].groupby(day).transform("first")
        orh = df["h"].where(hm < 600).groupby(day).cummax().groupby(day).ffill()
        c, prev_c = df["c"], df["c"].groupby(day).shift(1)
        brk = (hm >= 600) & (c > orh) & (prev_c <= orh)
        return brk & (day_open > prev_close * 1.02)
