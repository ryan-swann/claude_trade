from lab.plugin import Strategy


class Plugin(Strategy):
    name = "hammer_capitulation_1h"
    hypothesis = ("After a 24h drop of more than 8%, a 1H bar with a long lower wick (over 60% of its range) and a close in "
                  "the upper half shows forced sellers absorbed by bids at the low. Wide-range bounces clear 0.6% round trip costs; "
                  "capitulation setups are what has passed the trial screen so far, and this keys on the rejection candle rather than the drop alone.")
    source = "own idea: capitulation wick rejection (candlestick hammer under a deep drawdown)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.05, 24

    def entries(self, df):
        rng = (df["h"] - df["l"]).replace(0, float("nan"))
        wick = (df[["o", "c"]].min(axis=1) - df["l"]) / rng
        ret24 = df["c"] / df["c"].shift(24) - 1
        return (ret24 < -0.08) & (wick > 0.6) & (df["c"] > (df["h"] + df["l"]) / 2)
