from lab.plugin import Strategy


class Plugin(Strategy):
    name = "donchian55_trend_breakout_4h"
    hypothesis = ("Crypto coins that close at a new 55-bar (about 9 day) high while already above a rising 200-bar mean "
                  "keep trending, because slow information and retail chasing carry trend legs past costs")
    source = "Donchian channel / Turtle breakout family (trend following, Narang trend-following chapter)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.08, 18

    def entries(self, df):
        prior_high = df["c"].rolling(55).max().shift(1)
        ma200 = df["c"].rolling(200).mean()
        rising = ma200 > ma200.shift(10)
        return (df["c"] > prior_high) & (df["c"] > ma200) & rising
