import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "high_volume_up_bar_continuation"
    hypothesis = ('A 4-hour bar up more than 3% on more than twice its average volume is information arriving, and information-driven moves keep going; enter the next bar and hold up to 72 hours.')
    source = "Narang; docs/strategy-ideas.md C9"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.1, 18

    def entries(self, df):
        v = df["v"]
        return (df["c"] > df["o"] * 1.03) & (v > 2 * v.rolling(30).mean().shift(1))
