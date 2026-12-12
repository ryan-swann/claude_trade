import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "prior_low_failed_breakdown_15m"
    hypothesis = ("Stock long 15Min: after 10:00 ET, a bar trades below the prior session's low by less than 1% "
                  "and closes back above it on a green bar. The prior low is a level many traders watch, so stops "
                  "cluster just under it; a breakdown that fails inside one bar traps the sellers and forces them "
                  "to cover. Enter at the next open, 1% stop, 1.5% target, 3-hour time stop.")
    source = "trading folklore (failed breakdown / support reclaim); distinct from the live ORB and the failed-breakout shorts in the backlog"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 12

    def entries(self, df):
        g = df.groupby("session")
        prior_low = g["l"].min().shift(1)
        pl = df["session"].map(prior_low)
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        dipped = (df["l"] < pl) & (df["l"] > pl * 0.99)
        reclaimed = df["c"] > pl
        green = df["c"] > df["o"]
        return dipped & reclaimed & green & (hm >= 600) & (hm <= 870)
