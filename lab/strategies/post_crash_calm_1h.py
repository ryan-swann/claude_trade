from lab.plugin import Strategy


class Plugin(Strategy):
    name = "post_crash_calm_1h"
    hypothesis = ("After a coin loses more than 15% in a week, a quiet 24 hours (range under 6%) means forced "
                  "liquidation has finished; the first break of that quiet range upward starts the recovery. "
                  "Unlike shock-bar rebounds this waits for volatility to compress first.")
    source = "own idea: selloff rebound with a volatility-compression confirmation"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.08, 72

    def entries(self, df):
        hi = df["h"].rolling(24).max().shift(1)
        lo = df["l"].rolling(24).min().shift(1)
        crash = (df["c"].shift(1) / df["c"].shift(169) - 1) < -0.15
        return crash & (hi / lo - 1 < 0.06) & (df["c"] > hi)
