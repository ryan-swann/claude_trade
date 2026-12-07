import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "vwap_reversion_short"
    hypothesis = ('Mirror of vwap_reversion_long: a close more than 1.5% above the session VWAP after 10:30 with a red bar should revert toward VWAP, which institutions benchmark to.')
    source = "Narang, mean reversion; docs/strategy-ideas.md S2"
    asset = "stock"
    side = "short"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 12

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        tp = (df["h"] + df["l"] + df["c"]) / 3
        vwap = (tp * df["v"]).groupby(day).cumsum() / df["v"].groupby(day).cumsum().replace(0, np.nan)
        return (hm >= 630) & (df["c"] > vwap * 1.015) & (df["c"] < df["o"])
