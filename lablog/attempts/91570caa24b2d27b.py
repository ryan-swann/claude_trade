from lab.plugin import Strategy


class Plugin(Strategy):
    name = "big_gap_down_drift_short"
    hypothesis = ("A gap down of more than 5% in a large cap is almost always real news (earnings, guidance). "
                  "Institutions cannot finish selling at the open, so if it is still below the open at 10:00 ET "
                  "the drift continues into the close.")
    source = "own idea: intraday post-announcement drift"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.025, 0.05, 24

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        prev_c = df["session"].map(g["c"].last().shift(1))
        ix = df.index.tz_convert("America/New_York")
        ten = (ix.hour == 10) & (ix.minute == 0)
        return (o < prev_c * 0.95) & ten & (df["c"] < o)
