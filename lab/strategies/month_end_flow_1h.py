import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "month_end_flow_1h"
    hypothesis = ('Turn-of-month seasonality: institutional rebalancing and salary/DCA inflows concentrate in the last and first days of the month, so crypto drifts up from the final UTC day into the first; enter at 12:00 UTC on the last day of the month and hold up to 48h.')
    source = "Wilmott/Narang calendar effects; docs seasonality family"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.05, 48

    def entries(self, df):
        idx = df.index
        last_day = (idx + pd.Timedelta(days=1)).month != idx.month
        return pd.Series(last_day & (idx.hour == 12), index=idx)
