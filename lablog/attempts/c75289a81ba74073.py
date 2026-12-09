from lab.plugin import Strategy


class Plugin(Strategy):
    name = "mtf_dip_green_15m"
    hypothesis = ("Inside a 4-hour uptrend (15Min close above its 800-bar mean, roughly the 4H 50-bar mean), three red 15Min bars "
                  "in a row are short liquidity flushes; the first green close after them recovers within hours, and the 4H gate keeps out falling knives.")
    source = "trend and multi-timeframe filter family (docs/strategy-ideas.md crypto families); multi-timeframe filter idea"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.015, 0.03, 16

    def entries(self, df):
        c = df["c"]
        trend = c > c.rolling(800).mean()
        down = c.diff() < 0
        three_red = down.shift(1, fill_value=False) & down.shift(2, fill_value=False) & down.shift(3, fill_value=False)
        return trend & three_red & (c.diff() > 0)
