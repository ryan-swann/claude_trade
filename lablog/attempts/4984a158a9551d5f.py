import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "prior_low_sweep_reclaim_15m"
    hypothesis = ("Stop orders rest just below the prior session's low, so a 15Min bar that pierces that low "
                  "and then closes back above it (green) marks a liquidity sweep: the stops are filled and the "
                  "forced sellers are done, so a long over the next two hours can earn more than the 0.10% stock "
                  "round trip. Distinct from the failed-breakdown crypto 4H idea and the prior-high retest, since "
                  "it targets stop-runs through a prior-day low in a regular-session stock.")
    source = "liquidity sweep / stop-run reclaim (Wyckoff spring, ICT-style sweeps); new angle on the prior-session level family"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 8

    def entries(self, df):
        g = df.groupby("session")
        prior_low = g["l"].min().shift(1)
        pl = df["session"].map(prior_low)
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        pierced = df["l"] < pl
        reclaimed = df["c"] > pl
        green = df["c"] > df["o"]
        window = (hm >= 600) & (hm < 780)
        return pierced & reclaimed & green & window
