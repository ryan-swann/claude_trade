import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "weekend_low_vol_breakout"
    hypothesis = ('Thin weekend trading compresses price into a range (Friday 20:00 to Sunday 20:00 UTC); a break above it on Sunday night or Monday is carried by returning weekday flows.')
    source = "seasonality; volatility compression; docs/strategy-ideas.md C4"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 48

    def entries(self, df):
        t2 = df.index + pd.Timedelta(hours=4)
        dow = pd.Series(t2.dayofweek, index=df.index)
        hour = pd.Series(t2.hour, index=df.index)
        key = pd.Series((t2 + pd.Timedelta(days=2) - pd.Timestamp("1970-01-05", tz="UTC")).days // 7, index=df.index)
        weekend = dow >= 5
        window = (dow == 0) | ((dow == 1) & (hour < 4))
        rh = df["h"].where(weekend).groupby(key).cummax().groupby(key).ffill()
        c = df["c"]
        return window & (c > rh) & (c.shift(1) <= rh)
