import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "intraday_vwap_trend_pullback"
    hypothesis = ("On a stock already up more than 0.5% from the session open, a dip that touches the session VWAP and "
                  "closes back above it is a support test on a trend day; buyers defending VWAP carry the rally, so "
                  "it should beat random entries after 0.10% costs.")
    source = "Narang trend following; docs/strategy-ideas.md S1 (VWAP), trend-day pullback variant"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 12

    def entries(self, df):
        typ = (df["h"] + df["l"] + df["c"]) / 3
        pv = (typ * df["v"]).groupby(df["session"]).cumsum()
        vol = df["v"].groupby(df["session"]).cumsum()
        vwap = pv / vol
        day_open = df["o"].groupby(df["session"]).transform("first")
        after_open = df.groupby("session").cumcount() >= 6     # skip the first 30 minutes
        up_day = df["c"] > day_open * 1.005
        touch = (df["l"] <= vwap) & (df["c"] > vwap) & (df["c"] > df["o"])
        return up_day & touch & after_open
