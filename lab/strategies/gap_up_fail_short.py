import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "gap_up_fail_short"
    hypothesis = ('Mirror of the deep gap-down reclaim: a 2-8% overnight gap up that falls back below the session open by 10:00 ET shows overnight buyers were exhausted and the gap tends to fill; short with a 1.5%/3% bracket.')
    source = "gap-fill literature; mirror of gap_down_reclaim_deep"
    asset = "stock"
    side = "short"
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
        return (gap > 0.02) & (gap < 0.08) & (hm == 600) & (df["c"] < o) & (df["c"] < df["o"])
