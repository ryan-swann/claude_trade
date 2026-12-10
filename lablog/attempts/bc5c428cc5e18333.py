from lab.plugin import Strategy


class Plugin(Strategy):
    name = "nr7_trend_breakout_4h"
    hypothesis = ("A 4-hour bar with the narrowest range of the last 7 bars (NR7) marks a coil; when the next bar "
                  "closes above that bar's high while the close is above the 100-bar mean, the release tends to run in "
                  "the trend direction, so an 8% target can clear the 0.6% round-trip cost.")
    source = "Crabel, Day Trading with Short Term Price Patterns (NR7); docs/strategy-ideas.md C5/C6 family"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.08, 18

    def entries(self, df):
        rng = df["h"] - df["l"]
        nr7 = rng == rng.rolling(7).min()
        c = df["c"]
        trend = c > c.rolling(100).mean()
        breakout = c > df["h"].shift(1)
        return nr7.shift(1, fill_value=False) & breakout & trend
