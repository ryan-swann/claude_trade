from lab.plugin import Strategy


class Plugin(Strategy):
    name = "tight_range_rejection_1h"
    hypothesis = ("In a coin whose last 24 hours traded inside a tight 5% range, a 1H bar that closes in the bottom 10% "
                  "of its own range is a probe of the range low that buyers rejected when the next bar closes green; "
                  "range-bound prices revert toward the middle of the box. Long at the next open, 3% stop, 3% target, "
                  "24h cap. It is a flat-regime oscillator rule, not a shock rebound: the range filter excludes moves "
                  "that are already trending.")
    source = "range / oscillator reversion inside a flat regime (close-location value, Wilmott-style range trading)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.03, 24

    def entries(self, df):
        hi = df["h"].rolling(24).max()
        lo = df["l"].rolling(24).min()
        tight = (hi - lo) / df["c"] < 0.05
        rng = (df["h"] - df["l"]).replace(0, float("nan"))
        clv = (df["c"] - df["l"]) / rng
        probe_low = clv.shift(1) < 0.10
        green = df["c"] > df["o"]
        return tight & probe_low & green
