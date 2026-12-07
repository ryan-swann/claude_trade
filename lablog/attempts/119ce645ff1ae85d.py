import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "quiet_drop_reversion"
    hypothesis = ('A first-hour drop of more than 1% on below-normal first-hour volume carries little information in a large cap and tends to revert. Enter at 10:30.')
    source = "Paleologo; docs/strategy-ideas.md S13"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 60

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        day_open = df["o"].groupby(day).transform("first")
        fh_vol = df["v"].where(hm < 630).groupby(day).cumsum()
        per_day = df["v"].where(hm < 630).groupby(day).sum()
        avg20 = day.map(per_day.shift(1).rolling(20).mean())
        return (hm == 625) & (df["c"] < day_open * 0.99) & (fh_vol < avg20)
