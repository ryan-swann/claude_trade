import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "alt_wick_reversion"
    hypothesis = ("Liquidation wicks in altcoins revert: an hourly drop of more than 3 standard deviations of hourly returns that still closes above the bar's midpoint shows buyers absorbed forced selling.")
    source = "liquidation cascades; docs/strategy-ideas.md C7"
    timeframe = "1Hour"
    symbols = ('ETH/USD', 'SOL/USD', 'XRP/USD', 'DOGE/USD', 'LINK/USD', 'AVAX/USD', 'LTC/USD')
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.04, 24

    def entries(self, df):
        c = df["c"]
        r = c.pct_change()
        sd = r.rolling(720).std().shift(1)
        return (r < -3 * sd) & (c > (df["h"] + df["l"]) / 2)
