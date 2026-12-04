import numpy as np

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "quiet_range_breakout_4h"
    hypothesis = ("Volatility clusters: after an unusually quiet week, leverage and resting stops build up around a "
                  "narrow range, so a break above it tends to start a large expansion that dwarfs 0.6% round-trip "
                  "costs. Unlike earlier unconditional breakouts, it trades only breakouts out of compression.")
    source = "docs/books/wilmott-quant-finance/volatility-estimation.md (volatility clustering) and inside-the-black-box/conditioning-variables.md"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.12, 18

    def entries(self, df):
        c = df["c"]
        r = np.log(c).diff()
        quiet = r.rolling(42).std() < 0.7 * r.rolling(540).std()
        breakout = c > df["h"].shift(1).rolling(42).max()
        return breakout & quiet.shift(1, fill_value=False)
