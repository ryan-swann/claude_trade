import pandas as pd

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "atr_squeeze_breakout_1h"
    hypothesis = ("Crypto 1H volatility contracts when liquidity thins and then expands when a range is broken; "
                  "a close above the prior 24-hour high right after a 10-bar ATR falls below 0.6x its 50-bar ATR "
                  "should carry more than a 0.30% round trip, unlike random entries")
    source = "docs/books/wilmott (volatility compression precedes expansion); C5 family in docs/strategy-ideas.md"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.10, 72

    def entries(self, df):
        prev_close = df["c"].shift(1)
        tr = pd.concat([df["h"] - df["l"], (df["h"] - prev_close).abs(), (df["l"] - prev_close).abs()],
                       axis=1).max(axis=1)
        atr_fast = tr.rolling(10).mean()
        atr_slow = tr.rolling(50).mean()
        squeeze = (atr_fast < 0.6 * atr_slow).shift(1, fill_value=False)
        breakout = df["c"] > df["h"].shift(1).rolling(24).max()
        return squeeze & breakout
