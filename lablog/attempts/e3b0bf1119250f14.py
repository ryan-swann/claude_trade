import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "rsi2_uptrend_dip_1h"
    hypothesis = ('In a coin that is above its 200-hour mean, a 2-period RSI under 5 marks a short, sharp shakeout by '
                  'sellers that dip buyers tend to take back; a 3% stop and 4% target clear the 0.6% round-trip cost.')
    source = "Connors RSI-2 (oscillator pullback), adapted to crypto 1Hour; not in docs/strategy-ideas.md"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.04, 48

    def entries(self, df):
        c = df["c"]
        delta = c.diff()
        up = delta.clip(lower=0).rolling(2).mean()
        down = (-delta.clip(upper=0)).rolling(2).mean()
        rsi2 = 100 - 100 / (1 + up / down)
        trend = c > c.rolling(200).mean()
        cond = trend & (rsi2 < 5)
        return cond & ~cond.shift(1, fill_value=False)
