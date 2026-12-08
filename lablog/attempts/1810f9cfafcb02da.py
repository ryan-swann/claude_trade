import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "rsi_bullish_divergence_4h"
    hypothesis = ('Bullish momentum divergence: a 4-hour close at a new 42-bar low while RSI(14) is higher than it was at the previous 42-bar low '
                  'means selling pressure is exhausting; long next bar, 5% stop, 8% target, 72h. Momentum divergence is not in the lab yet.')
    source = "Wilmott/Narang oscillator divergence; docs/strategy-ideas.md (new family: divergence)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.08, 18

    def entries(self, df):
        c = df["c"]
        d = c.diff()
        up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
        dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
        rsi = 100 - 100 / (1 + up / dn)
        is_low = c <= c.rolling(42).min()
        rsi_at_low = rsi.where(is_low).ffill()
        prev_low_rsi = rsi_at_low.shift(1)
        cond = is_low & (rsi > prev_low_rsi)
        return cond & ~cond.shift(1, fill_value=False)
