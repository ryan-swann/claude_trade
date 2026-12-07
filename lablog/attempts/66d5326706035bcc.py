import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "first_half_hour_predicts_last_long"
    hypothesis = ('Documented intraday momentum: the sign of the 9:30-10:00 return predicts the 3:00-3:45 return. Go long at 3:00 PM when the first half hour gained more than 0.5%.')
    source = "Gao, Han, Li, Zhou (2018); docs/strategy-ideas.md S9"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.03, 9

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        day_open = df["o"].groupby(day).transform("first")
        fh_close = df["c"].where(hm == 595).groupby(day).ffill()
        fh_ret = fh_close / day_open - 1
        return (hm == 895) & (fh_ret > 0.005)
