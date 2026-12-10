import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "close_flip_exhaustion_4h"
    hypothesis = ("After three 4-hour bars in a row close in the bottom 30% of their range, sellers are pushing "
                  "price into the lows with no bounce; a green bar that closes in the top 20% of its range flips "
                  "control to buyers who absorbed the supply. Price-location exhaustion is a different signal from "
                  "the volume or RSI divergence tests, and a 4% stop with an 8% target gives the flip room to clear "
                  "the 0.30% per-side costs.")
    source = "Narang, short-term reversal; docs/strategy-ideas.md C7 family (shock reversion), new close-location angle"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.08, 18

    def entries(self, df):
        rng = (df["h"] - df["l"]).replace(0, float("nan"))
        pos = (df["c"] - df["l"]) / rng
        weak = pos < 0.30
        pushed_down = weak.shift(1, fill_value=False) & weak.shift(2, fill_value=False) & weak.shift(3, fill_value=False)
        flip = (pos > 0.80) & (df["c"] > df["o"])
        cond = pushed_down & flip
        return cond & ~cond.shift(1, fill_value=False)
