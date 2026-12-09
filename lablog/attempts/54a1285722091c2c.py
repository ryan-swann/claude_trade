import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "selling_exhaustion_5m"
    hypothesis = ('Stock long: after a 1% intraday drop, three red 5Min bars in a row with shrinking volume mean the sellers '
                  'are running out of size; a first green bar then tends to bounce, and with 0.10% round-trip stock costs a 0.8%/1.2% bracket can clear.')
    source = "volume-price divergence / selling exhaustion; Narang and Paleologo microstructure notes; not in strategy-ideas.md"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.008, 0.012, 12

    def entries(self, df):
        g = df.groupby("session")
        o0 = g["o"].transform("first")
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        red = (df["c"] < df["o"]).astype(bool)
        r1, r2, r3 = (red.shift(k).fillna(False).astype(bool) for k in (1, 2, 3))
        v1, v2, v3 = (df["v"].shift(k) for k in (1, 2, 3))
        dropped = (df["c"] / o0 - 1) < -0.01
        return (hm >= 600) & (hm <= 900) & dropped & r1 & r2 & r3 & (v1 < v2) & (v2 < v3) & (df["c"] > df["o"])
