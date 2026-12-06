import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "first_half_hour_predicts_last_short"
    hypothesis = ('Documented intraday momentum, short side: when the 9:30-10:00 return fell more than 0.5%, short at 3:00 PM and hold to the close.')
    source = "Gao, Han, Li, Zhou (2018); docs/strategy-ideas.md S9"
    asset = "stock"
    side = "short"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.03, 9

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        day_open = df["o"].groupby(day).transform("first")
        fh_close = df["c"].where(hm == 595).groupby(day).ffill()
        fh_ret = fh_close / day_open - 1
        return (hm == 895) & (fh_ret < -0.005)
