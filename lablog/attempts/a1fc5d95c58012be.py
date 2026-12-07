import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "rsi2_oversold_intraday"
    hypothesis = ('Connors-style: a 2-period RSI under 5 on 15-minute bars is a short-term oversold extreme; inside an uptrend (above the 20-session average close) it tends to revert up.')
    source = "Connors; docs/strategy-ideas.md S10"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.015, 0.01, 26

    def entries(self, df):
        day = df["session"]
        d = df["c"].diff()
        up = d.clip(lower=0).ewm(alpha=0.5, adjust=False).mean()
        dn = (-d).clip(lower=0).ewm(alpha=0.5, adjust=False).mean()
        rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))
        closes = df["c"].groupby(day).last()
        avg20 = day.map(closes.shift(1).rolling(20).mean())
        return (rsi < 5) & (df["c"] > avg20)
