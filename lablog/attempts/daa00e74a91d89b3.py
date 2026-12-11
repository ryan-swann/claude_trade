from lab.plugin import Strategy


class Plugin(Strategy):
    name = "blowoff_gap_fade_short"
    hypothesis = ("After a large cap has run up more than 8% in three sessions and gaps up again, late retail "
                  "buyers set the open. If it is below that open at 10:00 ET the buying is exhausted and "
                  "profit-taking runs into the close.")
    source = "own idea: short-side mirror of the multi-session washout; attention-driven overbuying"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 24

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        c = g["c"].last()
        run = df["session"].map((c / c.shift(3) - 1).shift(1))
        prev_c = df["session"].map(c.shift(1))
        ix = df.index.tz_convert("America/New_York")
        ten = (ix.hour == 10) & (ix.minute == 0)
        return (run > 0.08) & (o > prev_c * 1.01) & ten & (df["c"] < o)
