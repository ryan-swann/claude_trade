import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "up_day_streak_momentum_1h"
    hypothesis = ("Four green UTC days in a row mean steady, patient accumulation rather than a squeeze, and that flow "
                  "persists for several days because late buyers chase a slow trend; buying at the fourth daily close "
                  "rides the continuation, which over 72 hours can exceed the 0.6% round trip. Mirror of the down-streak "
                  "reversal, testing whether duration signals continuation on the upside.")
    source = "own idea: streak-length time-series momentum, mirror of down_day_streak_1h (a duration-based angle)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.08, 72

    def entries(self, df):
        day = df.index.floor("D")
        close = df["c"].groupby(day).last()
        green = (close > close.shift(1)).astype(int)
        streak = green.rolling(4).sum() == 4
        flags = pd.Series(day.map(streak), index=df.index).fillna(False).astype(bool)
        return flags & (df.index.hour == 23)
