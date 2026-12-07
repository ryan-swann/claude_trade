import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "selloff_rebound_quiet_1h"
    hypothesis = ('New angle on the selloff rebound: a 24-hour fall of more than 2.5 daily standard deviations on BELOW-average volume is a liquidity air pocket rather than news, so the first up hour after it should rebound more reliably.')
    source = "Narang, mean reversion; docs/strategy-ideas.md C1"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.06, 0.06, 48

    def entries(self, df):
        c = df["c"]
        daily_vol = c.pct_change().rolling(720).std() * 24 ** 0.5
        shock = c.pct_change(24) < -2.5 * daily_vol
        quiet = df["v"].rolling(24).sum() < df["v"].rolling(720).mean() * 24
        return shock & quiet & (c > df["o"])
