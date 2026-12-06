import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "power_hour_momentum"
    hypothesis = ("Late-day flows (index rebalancing, momentum funds) push the day's winners into the close: at 2:30 PM a stock up more than 1% on the day and above VWAP is bought and held to the close.")
    source = "intraday momentum literature (Gao et al.); docs/strategy-ideas.md S8"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.15, 78

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        tp = (df["h"] + df["l"] + df["c"]) / 3
        vwap = (tp * df["v"]).groupby(day).cumsum() / df["v"].groupby(day).cumsum().replace(0, np.nan)
        day_open = df["o"].groupby(day).transform("first")
        return (hm == 865) & (df["c"] > day_open * 1.01) & (df["c"] > vwap)
