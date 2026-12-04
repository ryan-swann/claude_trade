import numpy as np

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "uptrend_pullback_4h"
    hypothesis = ("In a long uptrend, a sharp 3-day pullback is mostly leveraged longs being liquidated rather than "
                  "new information, so price should recover over the next days. Related to the earlier 24h selloff "
                  "family, but at a slower horizon where the move is much larger than 0.6% round-trip costs.")
    source = "docs/books/inside-the-black-box/mean-reversion.md; slower-horizon follow-up to capitulation_bounce_1h"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.06, 0.12, 18

    def entries(self, df):
        c = np.log(df["c"])
        bars_3d = 18
        sd_3d = c.diff().rolling(180).std() * np.sqrt(bars_3d)
        fell = (c - c.shift(bars_3d)) < -2 * sd_3d.shift(bars_3d)
        uptrend = c.shift(bars_3d) > c.rolling(540).mean().shift(bars_3d)
        return fell & ~fell.shift(1, fill_value=False) & uptrend
