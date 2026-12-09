import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "higher_low_resume_4h"
    hypothesis = ('In a 4-hour uptrend (close above its 50-bar mean, and that mean rising) a pullback that makes a higher low '
                  '(6-bar low above the prior 6-bar low) and then closes above the previous bar high shows buyers defending structure, '
                  'so the resumption should beat random entries after costs.')
    source = "Paleologo / Narang trend structure; docs/strategy-ideas.md C2 (pullback family, new swing-structure definition)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        c = df["c"]
        mean50 = c.rolling(50).mean()
        trend = (c > mean50) & (mean50 > mean50.shift(10))
        low_now = df["l"].rolling(6).min()
        low_prev = df["l"].shift(6).rolling(6).min()
        higher_low = low_now > low_prev
        resume = c > df["h"].shift(1)
        cond = trend & higher_low & resume
        return cond & ~cond.shift(1, fill_value=False)
