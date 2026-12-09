import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "gap_down_reclaim_deep"
    hypothesis = ('v2 of gap_down_reclaim_long (v1 was near flat at -0.05%/trade): a deeper 2-8% overnight gap down bought back above the open by 10:00 ET carries more forced-selling overreaction, so the partial gap fill should be larger relative to the 0.10% round-trip cost.')
    source = "gap-fill literature; docs/strategy-ideas.md gap family, new reclaim angle"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.015, 0.03, 20

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        prev_close = g["c"].last().shift(1)
        pc = df["session"].map(prev_close)
        gap = o / pc - 1
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return (gap < -0.02) & (gap > -0.08) & (hm == 600) & (df["c"] > o) & (df["c"] > df["o"])
