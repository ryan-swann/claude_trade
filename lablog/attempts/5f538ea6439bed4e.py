import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "thin_high_fade_short"
    hypothesis = ("A 15Min bar that makes a new session high on volume under 0.6x its 20-bar average is a breakout "
                  "without participation; the high is not defended and the price gives it back, so shorting the next "
                  "bar's open with a 1% stop and 1% target should beat random entries after 0.10% stock costs.")
    source = "volume-price divergence family; trading folklore (failed breakouts); Narang"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 6

    def entries(self, df):
        prior_high = df.groupby("session")["h"].transform(lambda x: x.cummax().shift(1))
        vol_avg = df["v"].rolling(20).mean()
        new_high = df["h"] > prior_high
        thin = df["v"] < 0.6 * vol_avg
        cond = new_high & thin
        return cond & ~cond.shift(1, fill_value=False)
