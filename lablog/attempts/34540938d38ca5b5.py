import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "late_day_laggard_short"
    hypothesis = ('Late-day momentum on the short side: a stock already down more than 1% from its open and trading below '
                  'session VWAP at 2:30 PM ET keeps drifting lower into the close, as institutional selling and '
                  'benchmark-driven flow to VWAP is spread over the last hour; short it, exit by about 3:40 PM.')
    source = "Gao, Han, Li, Zhou (2018) intraday momentum; mirror of backlog S8 (power_hour_momentum) on the short side, late-day momentum family"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        pv = (df["c"] * df["v"]).groupby(df["session"]).cumsum()
        vv = df["v"].groupby(df["session"]).cumsum()
        vwap = pv / vv
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return (hm == 870) & (df["c"] / o - 1 < -0.01) & (df["c"] < vwap)
