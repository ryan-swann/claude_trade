import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "volume_spike_continuation"
    hypothesis = ("A 5-minute bar on more than 4x the session's average bar volume, closing in the top 20% of its range and above VWAP, marks information arrival; price tends to drift further the same way.")
    source = "Narang, data-driven alphas; docs/strategy-ideas.md S11"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 24

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        tp = (df["h"] + df["l"] + df["c"]) / 3
        vwap = (tp * df["v"]).groupby(day).cumsum() / df["v"].groupby(day).cumsum().replace(0, np.nan)
        v = df["v"]
        n = v.groupby(day).cumcount()
        prior_avg = (v.groupby(day).cumsum() - v) / n.replace(0, np.nan)
        rng = (df["h"] - df["l"]).replace(0, np.nan)
        top = (df["c"] - df["l"]) / rng >= 0.8
        return (n >= 3) & (v > 4 * prior_avg) & top & (df["c"] > vwap)
