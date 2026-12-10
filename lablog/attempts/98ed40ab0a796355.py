from lab.plugin import Strategy


class Plugin(Strategy):
    name = "ma_regime_flip_4h"
    hypothesis = ("After a long stretch below its 100-bar mean (30 of the last 40 4Hour bars closed under it), a coin that "
                  "closes back above that mean has usually finished a downtrend and starts a new trend, because holders "
                  "who sold in the decline are slow to re-enter and the flip brings in trend-following buyers. A long "
                  "entered on the next bar with a 3%/6% bracket and a 72h cap can clear 0.6% round-trip costs. Long only.")
    source = "moving-average regime change (trend following, Paleologo/Narang trend sections), distinct from er_regime_shift_4h"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        c = df["c"]
        mean100 = c.rolling(100).mean()
        below = (c < mean100).astype(float)
        was_below = below.shift(1).rolling(40).sum() >= 30
        return (c > mean100) & (c.shift(1) <= mean100.shift(1)) & was_below
