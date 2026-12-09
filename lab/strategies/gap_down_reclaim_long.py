import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "gap_down_reclaim_long"
    hypothesis = ('A 1-3% overnight gap down that is bought back above the session open by 10:00 ET means overnight sellers were absorbed; the gap then tends to partly fill intraday. Distinct from the ORB: it needs a gap and a reclaim of the open.')
    source = "gap-fill literature; docs/strategy-ideas.md gap family, new reclaim angle"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 20

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        prev_close = g["c"].last().shift(1)
        pc = df["session"].map(prev_close)
        gap = o / pc - 1
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return (gap < -0.01) & (gap > -0.03) & (hm == 600) & (df["c"] > o) & (df["c"] > df["o"])
