from lab.plugin import Strategy


class Plugin(Strategy):
    name = "gap_up_fail_short"
    hypothesis = ("A large cap that gaps up more than 2% but trades back below its open by 10:00 ET, with a red bar below the "
                  "opening bar low, has failed to attract follow-through buyers; the gap-holders become sellers and the gap "
                  "tends to fill into the close. Unlike blowoff_gap_fade_short it needs no prior run-up, only the failed confirmation.")
    source = "own idea: failed gap confirmation fade (opposite of big_gap_up_drift_long)"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.03, 24

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        l0 = g["l"].transform("first")
        prev_c = df["session"].map(g["c"].last().shift(1))
        ix = df.index.tz_convert("America/New_York")
        ten = (ix.hour == 10) & (ix.minute == 0)
        return (o > prev_c * 1.02) & ten & (df["c"] < l0) & (df["c"] < df["o"])
