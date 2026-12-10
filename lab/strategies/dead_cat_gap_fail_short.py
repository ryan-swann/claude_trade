from lab.plugin import Strategy


class Plugin(Strategy):
    name = "dead_cat_gap_fail_short"
    hypothesis = ("After a session that fell more than 4%, an opening gap up is mostly short covering. If it is "
                  "below today's open by 10:00 ET the bounce has no real buyers, and trapped dip buyers sell "
                  "into the afternoon.")
    source = "own idea: gap_up_fail_short conditioned on a prior-day crash (dead cat bounce)"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 24

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        prev_c = g["c"].last().shift(1)
        prev_ret = (g["c"].last() / g["o"].first() - 1).shift(1)
        ix = df.index.tz_convert("America/New_York")
        ten = (ix.hour == 10) & (ix.minute == 0)
        crash = df["session"].map(prev_ret) < -0.04
        gap = o > df["session"].map(prev_c) * 1.01
        return crash & gap & ten & (df["c"] < o)
