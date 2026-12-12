from lab.plugin import Strategy


class Plugin(Strategy):
    name = "extreme_zscore_floor_4h"
    hypothesis = ("When a 4H close is more than 3 standard deviations below its 60-bar (10 day) mean, the move is a liquidation "
                  "overshoot, and a green bar following shows selling exhaustion. A 3-sd threshold is rare enough that the "
                  "rebound has to be large to matter, so it can clear 0.6% costs.")
    source = "own idea: statistical extreme mean reversion (Wilmott-style z-score), deeper than prior band reversion tests"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.06, 18

    def entries(self, df):
        m = df["c"].rolling(60).mean()
        sd = df["c"].rolling(60).std()
        z = (df["c"] - m) / sd
        return (z.shift(1) < -3) & (df["c"] > df["o"])
