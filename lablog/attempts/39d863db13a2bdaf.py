import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "crypto_range_squeeze_breakout_1h"
    hypothesis = ("After a day of quiet trading, when the 24-hour high-low range is in the lowest 20% of its last 500 hours, "
                  "a close above the prior 24-hour high is an expansion from compression: resting stop orders sit just above "
                  "the range, so the break runs for several percent, enough to pay 0.6% round-trip costs.")
    source = "Wilmott, volatility compression; docs/strategy-ideas.md C5 (new rule: range-width rank and 24-bar high, not Bollinger bands)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 48

    def entries(self, df):
        hi24 = df["h"].rolling(24).max()
        lo24 = df["l"].rolling(24).min()
        width = (hi24 - lo24) / df["c"]
        squeeze = width <= width.rolling(500).quantile(0.2)
        breakout = df["c"] > hi24.shift(1)
        cond = squeeze.shift(1, fill_value=False) & breakout & (df["c"] > df["o"])
        return cond & ~cond.shift(1, fill_value=False)
