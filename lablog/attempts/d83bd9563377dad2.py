import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "drying_volume_low_4h"
    hypothesis = ("A 4-hour close at a new 7-day low on volume well below its 7-day average (the last day averages under 0.6x "
                  "the week) is selling running out of sellers: price falls without the crowd, so the low is more likely a floor.")
    source = "Narang; volume and price divergence family (docs/strategy-ideas.md sections on volume)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.08, 18

    def entries(self, df):
        c, v = df["c"], df["v"]
        new_low = c <= c.rolling(42).min()
        drying = v.rolling(6).mean() < 0.6 * v.rolling(42).mean()
        cond = new_low & drying
        return cond & ~cond.shift(1, fill_value=False)
