import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "late_day_loser_bounce"
    hypothesis = ("Stocks down more than 1.5% from the day's open at 3:00 PM ET that print a green 15Min bar tend to "
                  "bounce into the close: late forced or benchmark-driven selling is finished, and the day's losers get "
                  "short-covering. This is the opposite of power_hour_momentum (which buys winners), tested on losers.")
    source = "docs/strategy-ideas.md S8 power-hour family, opposite side; intraday reversal literature (Gao et al. 2018)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 3

    def entries(self, df):
        o = df.groupby("session")["o"].transform("first")
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return (hm == 900) & (df["c"] / o - 1 < -0.015) & (df["c"] > df["o"])
