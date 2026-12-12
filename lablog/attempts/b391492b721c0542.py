from lab.plugin import Strategy


class Plugin(Strategy):
    name = "big_gap_up_drift_long"
    hypothesis = ("A gap up of more than 3% in a large cap is usually earnings/guidance news. Institutions cannot "
                  "finish buying at the open, so if price is still above the open and above the opening bar high "
                  "at 10:00 ET the drift continues into the close. Mirror of big_gap_down_drift_short, which passed the trial screen.")
    source = "own idea: post-announcement drift, long side (mirror of trial winner)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.025, 0.05, 24

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        h0 = g["h"].transform("first")
        prev_c = df["session"].map(g["c"].last().shift(1))
        ix = df.index.tz_convert("America/New_York")
        ten = (ix.hour == 10) & (ix.minute == 0)
        return (o > prev_c * 1.03) & ten & (df["c"] > o) & (df["c"] > h0)
