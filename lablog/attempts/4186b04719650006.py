import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "orb_30_with_trend"
    hypothesis = ("A 30-minute opening range breakout taken only when the stock's last 5 session closes are rising; separates the live ORB idea from its 15-minute setting and adds a slow trend filter.")
    source = "live strategy, Narang trend; docs/strategy-ideas.md S6"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 72

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        orh = df["h"].where(hm < 600).groupby(day).cummax().groupby(day).ffill()
        c, prev_c = df["c"], df["c"].groupby(day).shift(1)
        brk = (hm >= 600) & (c > orh) & (prev_c <= orh)
        closes = df["c"].groupby(day).last()
        rising = day.map(closes.shift(1) > closes.shift(6))
        return brk & rising.fillna(False).astype(bool)
