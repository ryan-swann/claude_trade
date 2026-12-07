import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "vwap_reversion_long"
    hypothesis = ('Large caps rarely stray far from the session VWAP because institutions benchmark fills to it; a close more than 1.5% below VWAP after 10:30 with a green bar should revert part of the way.')
    source = "Narang, mean reversion; docs/strategy-ideas.md S1"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 12

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        tp = (df["h"] + df["l"] + df["c"]) / 3
        vwap = (tp * df["v"]).groupby(day).cumsum() / df["v"].groupby(day).cumsum().replace(0, np.nan)
        return (hm >= 630) & (df["c"] < vwap * 0.985) & (df["c"] > df["o"])
