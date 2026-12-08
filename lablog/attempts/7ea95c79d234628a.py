import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "er_regime_shift_wide_4h"
    hypothesis = ('Crypto alternates between choppy and trending regimes; when the 14-bar efficiency ratio (net move over path length) '
                  'rises through 0.4 after sitting below 0.2 in the last 6 bars, a new trend is starting; a 4% stop and 12% target give it '
                  'room to outrun the 0.6% round-trip cost, unlike the 3%/6% version which lost on exits.')
    source = "Kaufman efficiency ratio (regime transition from chop to trend); new idea, not in docs/strategy-ideas.md"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.12, 18

    def entries(self, df):
        c = df["c"]
        net = (c - c.shift(14)).abs()
        path = c.diff().abs().rolling(14).sum()
        er = (net / path).fillna(0.0)
        was_flat = (er < 0.2).rolling(6).max().fillna(0).astype(bool)
        crossed = (er > 0.4) & (er.shift(1) <= 0.4)
        above_mean = c > c.rolling(20).mean()
        return (crossed & was_flat & above_mean).fillna(False)
