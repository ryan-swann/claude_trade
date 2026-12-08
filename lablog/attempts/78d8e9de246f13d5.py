import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "lunch_range_low_fade_15m"
    hypothesis = ("Stock long: the 11:30-12:00 ET range low is a liquidity level in thin midday trade; when a 15Min bar "
                  "dips to within 0.1% of that low after 12:00 and closes green above it, the dip is faded back toward "
                  "the range as lunch volume fades, the inverse of the lunch-range breakout (S12), which failed to break.")
    source = "docs/strategy-ideas.md S12 (lunch range), inverted to a fade; Paleologo microstructure, mean reversion in thin flow"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.008, 0.006, 8

    def entries(self, df):
        local = df.index.tz_convert("America/New_York")
        mins = local.hour * 60 + local.minute
        morning_low = df["l"].where((mins >= 690) & (mins < 720))
        range_low = morning_low.groupby(df["session"]).transform("min")
        touch = df["l"] <= range_low * 1.001
        green = df["c"] > df["o"]
        window = (mins >= 720) & (mins < 810)
        cond = window & touch & green & (df["c"] > range_low)
        return cond & ~cond.shift(1, fill_value=False)
