import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "month_start_flow"
    hypothesis = ('Month-start inflows (ETF creations, payroll and DCA buys) lift crypto in the first days of the month. Enter at 00:00 UTC on the 1st, hold 72 hours.')
    source = "seasonality; docs/strategy-ideas.md C8"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.1, 72

    def entries(self, df):
        nxt = df.index + pd.Timedelta(hours=1)
        return pd.Series((nxt.day == 1) & (nxt.hour == 0), index=df.index)
