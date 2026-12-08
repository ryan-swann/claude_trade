import numpy as np

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "round_level_break_15m"
    hypothesis = ("Limit orders cluster at round dollar prices, so a 15-minute close that breaks up through "
                  "the next $5 level on a green bar tends to follow through for a few bars before stalling")
    source = "trading folklore (round-number levels); market microstructure limit-order clustering"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        ny = df.index.tz_convert("America/New_York")
        minute = ny.hour * 60 + ny.minute
        window = (minute >= 600) & (minute <= 900)              # 10:00 to 3:00 ET
        prev_c = df["c"].shift(1)
        level = (np.floor(prev_c / 5) + 1) * 5                  # next $5 level above the prior close
        cross = (df["c"] >= level) & (prev_c < level)
        green = df["c"] > df["o"]
        return (cross & green & window).fillna(False)
