import pandas as pd

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "flat_regime_band_reversion_4h"
    hypothesis = ("In a choppy 4-hour regime (20-bar Kaufman efficiency ratio below 0.2, so price goes nowhere), a close "
                  "more than 2 standard deviations below its 20-bar mean is an overshoot that snaps back; buying the first "
                  "green bar after it captures the reversion. The 4% target clears the 0.6% round-trip cost.")
    source = "Kaufman efficiency ratio regime filter; Bollinger band reversion (docs/books Wilmott, volatility)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.04, 18

    def entries(self, df):
        c = df["c"]
        mean = c.rolling(20).mean()
        sd = c.rolling(20).std()
        net = (c - c.shift(20)).abs()
        path = c.diff().abs().rolling(20).sum()
        flat = (net / path) < 0.2
        dip = c < mean - 2 * sd
        green = c > df["o"]
        return flat & green & dip.shift(1, fill_value=False).astype(bool)
