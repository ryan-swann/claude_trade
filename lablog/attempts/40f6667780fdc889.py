import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "london_asia_range_break_1h"
    hypothesis = ('The overnight Asia session (00:00-07:00 UTC) builds a thin range; when London opens and the 07:00 UTC hourly bar '
                  'closes above that range high on a green bar, the break is backed by the European liquidity injection, '
                  'so it should carry 3-6% before fading, enough to clear 0.30% costs per side.')
    source = "session-range breakout (London open); seasonality literature; docs/strategy-ideas.md C3 (time-of-day family)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 8

    def entries(self, df):
        day = pd.Series(df.index.date, index=df.index)
        hour = pd.Series(df.index.hour, index=df.index)
        asia_high = df["h"].where(hour < 7).groupby(day).transform("max")
        return ((hour == 7) & (df["c"] > asia_high) & (df["c"] > df["o"])).fillna(False)
