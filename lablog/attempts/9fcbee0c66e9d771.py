import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "vol_spike_capitulation_1h"
    hypothesis = ('Forced liquidations show up as a burst of realized volatility during a drawdown: 24h realized vol above 3x its 30-day median while price is more than 10% under its 7-day high marks capitulation, after which liquidity providers earn a rebound that exceeds the 0.30% costs. Event-based like the deep trial winners, but keyed on volatility rather than return.')
    source = "Paleologo vol-regime notes; docs/strategy-ideas.md volatility family"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.08, 72

    def entries(self, df):
        c = df["c"]
        vol = c.pct_change().rolling(24).std()
        base = vol.rolling(720).median()
        dd = c / c.rolling(168).max() - 1
        cond = (vol > 3 * base) & (dd < -0.10)
        return cond & ~cond.shift(1, fill_value=False)
