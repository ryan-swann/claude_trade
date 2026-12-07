import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "orb_fail_reversal"
    hypothesis = ("Failed breakouts trap late buyers: when price closes above the 15-minute opening range high and then closes back inside within 3 bars, the trapped longs' stops push it lower.")
    source = "trading folklore; docs/strategy-ideas.md S7"
    asset = "stock"
    side = "short"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 24

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        orh = df["h"].where(hm < 585).groupby(day).cummax().groupby(day).ffill()
        c = df["c"]
        brk = ((hm >= 585) & (c > orh)).astype(float)
        recent = brk.groupby(day).shift(1).groupby(day).rolling(3, min_periods=1).max().reset_index(level=0, drop=True)
        return (hm >= 590) & (c < orh) & (recent.reindex(df.index) > 0)
