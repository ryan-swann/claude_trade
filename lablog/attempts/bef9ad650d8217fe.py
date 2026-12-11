from lab.plugin import Strategy


class Plugin(Strategy):
    name = "er_regime_shift_4h"
    hypothesis = ("When a coin stops chopping and starts trending (Kaufman efficiency ratio over 20 4H bars jumps "
                  "from under 0.3 to over 0.5), the new trend tends to persist for days because late traders chase "
                  "the first clean move; a green close above the 50-bar mean confirms it. Moves of 6% or more "
                  "should clear 0.6% round-trip costs.")
    source = "Kaufman, Trading Systems and Methods (efficiency ratio); regime-shift trend following (Narang, trend)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        c = df["c"]
        change = c.diff(20).abs()
        path = c.diff().abs().rolling(20).sum()
        er = (change / path.replace(0, float("nan"))).fillna(0)
        mean50 = c.rolling(50).mean()
        green = c > df["o"]
        shift = (er > 0.5) & (er.shift(1) < 0.3)
        return shift & green & (c > mean50)
