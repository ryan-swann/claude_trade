import numpy as np

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "steady_grind_momentum_4h"
    hypothesis = ("Trends built from many small steps attract less attention than jumps, so they are "
                  "underreacted to and continue. Unlike the failed weekly-high breakout, which bought a "
                  "spike, this buys when 14 days of return are positive and unusually smooth (high "
                  "efficiency ratio), with a wide target and 72h hold so 0.30% per side is small.")
    source = "docs/books/inside-the-black-box/trend-following.md; information-discreteness momentum idea"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.06, 0.12, 18

    def entries(self, df):
        c = df["c"]
        move = np.log(c).diff(84)
        path = np.log(c).diff().abs().rolling(84).sum()
        smooth = move / path > 0.2
        return smooth & ~smooth.shift(1, fill_value=False)
