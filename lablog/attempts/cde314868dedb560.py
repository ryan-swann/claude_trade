import numpy as np

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "weekend_dislocation_1h"
    hypothesis = ("Crypto books are thin at weekends (banks, ETFs and CME shut), so a large weekend fall overshoots "
                  "as forced sellers meet little liquidity; it should partly reverse once weekday capital returns "
                  "Monday. The move targeted is several percent, well above 0.6% round-trip costs.")
    source = "docs/books/inside-the-black-box/mean-reversion.md (liquidity provision), conditioned on the weekly liquidity cycle"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.06, 0.08, 72

    def entries(self, df):
        c = df["c"]
        daily_sd = np.log(c).diff().rolling(720).std() * np.sqrt(24)
        weekend = np.log(c / c.shift(48))
        sunday_close = (df.index.dayofweek == 6) & (df.index.hour == 23)
        # volatility is measured before the weekend; 2-day move beyond 1 sd of a 2-day move
        return sunday_close & (weekend < -daily_sd.shift(48) * np.sqrt(2))
