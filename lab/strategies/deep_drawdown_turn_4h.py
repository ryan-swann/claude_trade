from lab.plugin import Strategy


class Plugin(Strategy):
    name = "deep_drawdown_turn_4h"
    hypothesis = ("A coin more than 40% below its 90-day high has lost its leveraged and tourist holders. The "
                  "first close above the prior 7-day high shows demand returning to a thin order book, so the "
                  "recovery leg is large relative to 0.6% round-trip cost.")
    source = "own idea: long-horizon reversal with a short-horizon trend confirmation"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.10, 18

    def entries(self, df):
        week_hi = df["h"].rolling(42).max().shift(1)
        deep = df["c"] < 0.6 * df["h"].rolling(540).max()
        up = df["c"] > week_hi
        return deep & up & ~up.shift(1, fill_value=False)
