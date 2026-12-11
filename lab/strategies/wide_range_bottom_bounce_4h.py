import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "wide_range_bottom_bounce_4h"
    hypothesis = ("In a coin that has swung more than 15% over the last 7 days, a green 4H bar that closes in the "
                  "bottom 10% of that week's range marks a retest of the range floor where dip buyers are concentrated; "
                  "the swing is large enough that a 6% target clears the 0.6% round trip. Unlike flat-range bounces, "
                  "the wide-range filter keeps the signal to volatile, trading markets rather than dead ones.")
    source = "own idea: range-position reversion gated by range width (mirror of range_floor_bounce_1h's flat-range filter)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        hh = df["h"].rolling(42).max()
        ll = df["l"].rolling(42).min()
        width = (hh - ll) / ll
        pos = (df["c"] - ll) / (hh - ll)
        return (width > 0.15) & (pos < 0.10) & (df["c"] > df["o"])
