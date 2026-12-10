import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "prior_midpoint_reclaim_15m"
    hypothesis = ("Stock opens below the midpoint of yesterday's high-low range, then a green 15Min bar closes back above that "
                  "midpoint between 10:00 and 11:30 ET; the reclaimed midpoint becomes support and price tends to run toward "
                  "yesterday's high, a level-based continuation distinct from gap and opening-range entries.")
    source = "docs/strategy-ideas.md stock family (level reclaim, new angle: prior-session range midpoint); Paleologo level ideas"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 16

    def entries(self, df):
        g = df.groupby("session")
        day_open = g["o"].transform("first")
        prev_hi = df["session"].map(g["h"].max().shift(1))
        prev_lo = df["session"].map(g["l"].min().shift(1))
        mid = (prev_hi + prev_lo) / 2
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        crossed = (df["c"] > mid) & (df["c"].shift(1) <= mid)
        return crossed & (day_open < mid) & (df["c"] > df["o"]) & (hm >= 600) & (hm <= 690)
