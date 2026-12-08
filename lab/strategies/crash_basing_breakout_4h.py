from lab.plugin import Strategy


class Plugin(Strategy):
    name = "crash_basing_breakout_4h"
    hypothesis = ("After a coin falls more than 20 percent in two weeks, forced selling ends and it builds a base; the "
                  "first close above the prior three days' high shows buyers have taken over and shorts must cover. "
                  "Unlike the selloff rebounds, it waits for the base instead of buying the fall.")
    source = "liquidation-cycle reasoning; new angle on the selloff family (delayed, confirmed entry)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.06, 0.12, 18

    def entries(self, df):
        c = df["c"]
        crashed = (c.pct_change(84) < -0.20).shift(1, fill_value=False).rolling(18).max() > 0
        breakout = c > df["h"].shift(1).rolling(18).max()
        return crashed & breakout & ~breakout.shift(1, fill_value=False)
