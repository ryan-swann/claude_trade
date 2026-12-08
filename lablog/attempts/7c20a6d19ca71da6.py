import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "failed_breakdown_reclaim_4h"
    hypothesis = ('A 4-hour close below the prior 42-bar (7-day) low is a stop run: stops and liquidations are triggered, and when the next bar closes back above that low the forced sellers are done and shorts are trapped, so price follows the reclaim up.')
    source = "original idea: liquidity sweep / stop-run reclaim; not in docs/books"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.06, 12

    def entries(self, df):
        c = df["c"]
        lvl = df["l"].rolling(42).min().shift(1)
        breakdown = c.shift(1) < lvl.shift(1)
        reclaim = c > lvl
        cond = breakdown & reclaim
        return cond & ~cond.shift(1, fill_value=False)
