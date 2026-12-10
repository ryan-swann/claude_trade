import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "inside_bar_breakout_15m"
    hypothesis = ("Stock long 15Min: an inside bar (high and low both inside the prior bar, the mother bar) is a "
                  "one-bar volatility contraction; a close back above the mother bar's high while price is above "
                  "session VWAP means the compression resolved up with buyers in control, and the 1.5% target "
                  "clears the 0.10% round-trip cost with room to spare.")
    source = "price action / inside-bar pattern; docs/strategy-ideas.md compression family, short-horizon version"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        s = df["session"]
        same = (s == s.shift(1)) & (s == s.shift(2))
        inside = (df["h"].shift(1) < df["h"].shift(2)) & (df["l"].shift(1) > df["l"].shift(2))
        vwap = (df["c"] * df["v"]).groupby(s).cumsum() / df["v"].groupby(s).cumsum()
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return same & inside & (df["c"] > df["h"].shift(2)) & (df["c"] > vwap) & (hm >= 600) & (hm <= 900)
