import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "macd_uptrend_cross_4h"
    hypothesis = ("In an established uptrend, the MACD histogram turning positive marks momentum re-accelerating "
                  "after a pause; trend followers add into it with a lag, so the next several days drift up. "
                  "Gating on the 200-bar mean keeps only uptrends, and an 8% target with a 4% stop lets a "
                  "re-accelerating move clear the 0.6% round trip several times over.")
    source = "Moving-average convergence/divergence trend signal (Appel); time-series momentum literature (Moskowitz, Ooi, Pedersen)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.08, 18

    def entries(self, df):
        close = df["c"]
        macd = close.ewm(span=12, adjust=False).mean() - close.ewm(span=26, adjust=False).mean()
        hist = macd - macd.ewm(span=9, adjust=False).mean()
        cross_up = (hist > 0) & (hist.shift(1) <= 0)
        uptrend = close > close.rolling(200).mean()
        return (cross_up & uptrend).fillna(False)
