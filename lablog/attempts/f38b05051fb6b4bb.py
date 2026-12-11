from lab.plugin import Strategy


class Plugin(Strategy):
    name = "rising_lows_staircase_4h"
    hypothesis = ("A crypto coin that prints four successive higher lows on 4-hour bars while closing above its 50-bar mean "
                  "shows persistent spot demand that buys every dip; the staircase is a different trend signal from "
                  "breakouts or moving-average crosses, and a 6% target is large enough to clear 0.60% round-trip costs.")
    source = "price-structure trend definition (Dow higher-lows); trend family, new structure-based filter"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        lo, c, o = df["l"], df["c"], df["o"]
        stair = (lo > lo.shift(1)) & (lo.shift(1) > lo.shift(2)) & (lo.shift(2) > lo.shift(3)) & (lo.shift(3) > lo.shift(4))
        return stair & (c > c.rolling(50).mean()) & (c > o)
