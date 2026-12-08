from lab.plugin import Strategy


class Plugin(Strategy):
    name = "close_accumulation_4h"
    hypothesis = ("Wyckoff-style accumulation: when three 4-hour bars in a row close in the top fifth of their range "
                  "while the price is still lower than 14 bars ago, buyers are taking supply under a falling market "
                  "and the close location, not the volume, carries the signal; long, 3/6 bracket, 72h hold.")
    source = "Wyckoff accumulation (close-location value); volume-price divergence family, not in docs/strategy-ideas.md"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        rng = df["h"] - df["l"]
        clv = (df["c"] - df["l"]) / rng
        top = (clv > 0.8).astype(float)
        three_top = top.rolling(3).min() == 1
        falling = df["c"].diff(14) < 0
        cond = three_top & falling
        return cond & ~cond.shift(1, fill_value=False)
