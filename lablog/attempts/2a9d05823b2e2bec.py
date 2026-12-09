import pandas as pd

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "session_low_zone_reversal"
    hypothesis = ("Stocks that fall more than 1% from the open and then sit in the bottom 15% of their session range "
                  "after 11 AM tend to bounce off intraday liquidity near the session low, a zone with resting bids, "
                  "so a green bar there earns more than random timing after 0.10% round-trip costs.")
    source = "docs/strategy-ideas.md (range-position idea, not in backlog); intraday support literature (Narang)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct = 0.01
    tp_pct = 0.015
    max_hold_bars = 8           # two hours at 15Min

    def entries(self, df):
        g = df.groupby("session")
        day_open = g["o"].transform("first")
        day_low = g["l"].cummin()
        day_high = g["h"].cummax()
        rng = day_high - day_low
        pos = (df["c"] - day_low) / rng.where(rng > 0)
        drop_from_open = day_low / day_open - 1
        et = df.index.tz_convert("America/New_York")
        minutes = pd.Series(et.hour * 60 + et.minute, index=df.index)
        return ((drop_from_open <= -0.01)
                & (pos <= 0.15)
                & (rng / day_open >= 0.02)
                & (df["c"] > df["o"])
                & (minutes >= 660)).fillna(False)
