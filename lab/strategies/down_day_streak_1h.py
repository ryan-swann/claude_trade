import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "down_day_streak_1h"
    hypothesis = ("Four red UTC days in a row exhaust retail sellers and flush leveraged longs over time rather "
                  "than in one shock; buying at the fourth daily close catches the relief bounce, which over "
                  "72 hours is several percent and clears the 0.6% round trip. Duration, not size, is the signal.")
    source = "own idea: streak-length mean reversion, unlike the magnitude-based selloff rebounds"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.08, 72

    def entries(self, df):
        day = df.index.floor("D")
        close = df["c"].groupby(day).last()
        red = (close < close.shift(1)).astype(int)
        streak = red.rolling(4).sum() == 4
        flags = pd.Series(day.map(streak), index=df.index).fillna(False).astype(bool)
        return flags & (df.index.hour == 23)
