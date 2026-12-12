from lab.plugin import Strategy


class Plugin(Strategy):
    name = "double_bottom_volume_dryup_4h"
    hypothesis = ("A double bottom in a crypto coin: the last 12 bars revisited within 1% of the 30-bar low, on "
                  "volume well under the 30-bar average, so sellers are exhausted at the second test. A green 4H "
                  "close above the prior close confirms the floor. The 6% target clears the 0.6% round trip, and the "
                  "volume dry-up separates a real double bottom from a grind lower on rising selling.")
    source = "own idea: classic double-bottom support test, volume-divergence version (Wilmott, price and volume)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        floor = df["l"].rolling(30).min().shift(1)
        retest = df["l"].rolling(12).min().shift(1) <= floor * 1.01
        dryup = df["v"].rolling(6).mean() < 0.7 * df["v"].rolling(30).mean()
        green = (df["c"] > df["o"]) & (df["c"] > df["c"].shift(1))
        return retest & dryup & green
