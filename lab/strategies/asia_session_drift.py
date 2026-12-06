import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "asia_session_drift"
    hypothesis = ('Time-of-day drift: when the prior 24 hours were positive, crypto tends to keep drifting up through the Asian session. Enter at 00:00 UTC, exit at 08:00 UTC.')
    source = "seasonality literature; docs/strategy-ideas.md C3"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 8

    def entries(self, df):
        t = df.index
        return pd.Series(t.hour == 23, index=df.index) & (df["c"] > df["c"].shift(24))
