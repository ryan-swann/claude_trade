import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "green_candle_streak_trend_4h"
    hypothesis = ("Four straight green 4H bars while the close sits above its 200-bar mean means buyers are "
                  "persistently in control of a trend, not just bouncing; intraday trend persistence in crypto "
                  "lets the move run past the 0.6% round trip. Buy the next open after the fourth green bar, "
                  "with a streak filter on the trend rather than a magnitude or pullback rule.")
    source = "own idea: run-length trend persistence (time-series momentum family), mirror of down_day_streak"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.08, 12

    def entries(self, df):
        green = (df["c"] > df["o"]).astype(int)
        streak = green.rolling(4).sum() == 4
        trend = df["c"] > df["c"].rolling(200).mean()
        return streak & trend
