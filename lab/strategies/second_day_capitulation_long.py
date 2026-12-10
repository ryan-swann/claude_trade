from lab.plugin import Strategy


class Plugin(Strategy):
    name = "second_day_capitulation_long"
    hypothesis = ("After a session that fell more than 4% from open to close, a further gap down is the last "
                  "wave of margin and risk-limit selling. If the stock is back above today's open by 10:00 ET, "
                  "that supply has been absorbed and a relief rally follows into the close.")
    source = "own idea: two-day version of the gap_down_reclaim family that passed the trial screen"
    asset = "stock"
    side = "long"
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
        gap = o < df["session"].map(prev_c) * 0.99
        return crash & gap & ten & (df["c"] > o)
