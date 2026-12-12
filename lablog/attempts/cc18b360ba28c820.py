from lab.plugin import Strategy


class Plugin(Strategy):
    name = "stoch_flat_range_turn_4h"
    hypothesis = ("In a coin that is going sideways (20-bar efficiency ratio under 0.3), a 14-bar stochastic %K that drops below 10 "
                  "marks the bottom of the range; when it turns back up through 10 the range floor is holding and price tends to "
                  "return toward the middle. A 6% target clears 0.6% round-trip costs; the flat-regime filter keeps it away from "
                  "selloffs, which the RSI and band versions already cover.")
    source = "own idea: Lane stochastic oscillator turn inside a range regime (range-reversion family)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.06, 12

    def entries(self, df):
        hh = df["h"].rolling(14).max()
        ll = df["l"].rolling(14).min()
        k = 100 * (df["c"] - ll) / (hh - ll)
        change = df["c"].diff(20).abs()
        path = df["c"].diff().abs().rolling(20).sum()
        er = change / path
        return (er < 0.3) & (k.shift(1) <= 10) & (k > 10) & (df["c"] > df["o"])
