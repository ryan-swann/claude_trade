import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "rsi_bullish_divergence_4h"
    hypothesis = ("On 4-hour crypto bars, price making a lower low while 14-period RSI makes a higher low (bullish "
                  "divergence) while RSI is still oversold means the selling is losing momentum; a green bar confirms "
                  "it, and the move can run to 6% before costs.")
    source = "Wilder (RSI divergence); oscillator family, not yet in the lab"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        c = df["c"]
        delta = c.diff()
        up = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
        down = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
        rsi = 100 - 100 / (1 + up / down.replace(0, np.nan))
        low_recent = df["l"].rolling(15).min()
        low_prior = low_recent.shift(15)
        rsi_recent = rsi.rolling(15).min()
        rsi_prior = rsi_recent.shift(15)
        divergence = (low_recent < low_prior) & (rsi_recent > rsi_prior) & (rsi_recent < 35)
        confirm = c > df["h"].shift(1)
        cond = divergence & confirm
        return cond & ~cond.shift(1, fill_value=False)
