from lab.plugin import Strategy


class Plugin(Strategy):
    name = "prior_high_retest_15m"
    hypothesis = ("A stock that gaps open above yesterday's high has accepted higher prices; when it pulls back to within 0.2% of that old high "
                  "without breaking below 0.5%, and a 15Min bar closes green back above it, buyers defend the old high as support, so the bounce "
                  "should beat random entries after 0.10% round-trip costs.")
    source = "support/resistance flip of a prior-day level (trading folklore); docs/strategy-ideas.md S5 gap-and-go family"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        prior_high = df.groupby("session")["h"].max().shift(1)
        ph = df["session"].map(prior_high)
        day_open = df.groupby("session")["o"].transform("first")
        retest = (day_open > ph) & (df["l"] <= ph * 1.002) & (df["l"] >= ph * 0.995) & (df["c"] > ph) & (df["c"] > df["o"])
        return retest & (retest.groupby(df["session"]).cumsum() == 1)
