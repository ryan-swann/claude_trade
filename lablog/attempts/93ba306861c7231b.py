import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "first_hour_midpoint_hold_15m"
    hypothesis = ("A stock that rallies more than 1% in its first hour (9:30-10:30 ET) and then pulls back to the "
                  "midpoint of that first-hour range, then holds above it on a green bar, is defended by the buyers "
                  "who built the move; the midpoint is a value anchor distinct from VWAP and the opening-range breakout, "
                  "so the continuation should beat the 0.10% round-trip stock cost.")
    source = "opening-range retracement / value-area anchoring (Narang); new anchor, not the ORB or VWAP family"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 12

    def entries(self, df):
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        s = df["session"]
        first = df[hm < 630]                      # first-hour bars start 9:30, 9:45, 10:00, 10:15
        fg = first.groupby("session")
        hi = s.map(fg["h"].max())
        lo = s.map(fg["l"].min())
        fc = s.map(fg["c"].last())
        o = s.map(df.groupby("session")["o"].first())
        mid = (hi + lo) / 2
        up_hour = fc / o - 1 > 0.01
        cond = (hm >= 630) & (hm <= 780) & up_hour & (df["l"] <= mid * 1.0025) & (df["c"] > mid) & (df["c"] > df["o"])
        n = cond.astype(int).groupby(s).cumsum()  # at most one entry per session
        return cond & (n == 1)
