import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "vol_spike_capitulation_4h"
    hypothesis = ('Same capitulation idea as the 1h volatility-spike version, restated on 4H bars as a robustness check rather than a tune: 5-day realized vol above 3x its 60-day median with price over 10% under its 14-day high marks forced selling.')
    source = "Paleologo vol-regime notes; sibling of vol_spike_capitulation_1h"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.08, 18

    def entries(self, df):
        c = df["c"]
        vol = c.pct_change().rolling(30).std()
        base = vol.rolling(360).median()
        dd = c / c.rolling(84).max() - 1
        cond = (vol > 3 * base) & (dd < -0.10)
        return cond & ~cond.shift(1, fill_value=False)
