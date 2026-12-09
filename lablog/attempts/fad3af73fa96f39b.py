import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "monday_after_weak_friday"
    hypothesis = ('Stock day-of-week effect: when the prior Friday session closed more than 1% lower, Monday morning '
                  'selling tends to exhaust by 10:00 ET as weekend news is digested, so a long bought at the 10:00 ET bar '
                  'should drift up toward a 1.5% target; the 1.5% target is well above the 0.10% round-trip stock cost.')
    source = "day-of-week / weekend effects in equities (docs/strategy-ideas.md seasonality, new stock angle)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 20

    def entries(self, df):
        daily = df.groupby("session")["c"].last()
        prev_ret = daily.pct_change().shift(1)
        pr = df["session"].map(prev_ret)
        is_monday = pd.to_datetime(df["session"]).dt.dayofweek == 0
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return is_monday & (pr < -0.01) & (hm == 600)
