from lab.plugin import Strategy


class Plugin(Strategy):
    name = "pivot_s1_reclaim_15m"
    hypothesis = ("Floor-trader pivots are computed from the prior session's high, low and close (P = (H+L+C)/3, "
                  "S1 = 2P - H), so many traders watch the same level. A 15Min bar that trades through S1 and closes "
                  "back above it between 9:45 and 11:00 ET is a failed stop run: sellers who pushed price below the "
                  "level are trapped. Long at the next bar, 1% stop, 1% target, 3 hour cap. This is a new level type "
                  "(computed pivots, not prior highs or lows) that the stock family has not used; the 0.10% round trip "
                  "is small against the 1% target.")
    source = "floor-trader pivot points (classical pivots); docs/strategy-ideas.md stock level-reclaim family, new level type"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 12

    def entries(self, df):
        g = df.groupby("session")
        day_h = g["h"].max().shift(1)
        day_l = g["l"].min().shift(1)
        day_c = g["c"].last().shift(1)
        h = df["session"].map(day_h)
        lo = df["session"].map(day_l)
        c_prev = df["session"].map(day_c)
        p = (h + lo + c_prev) / 3
        s1 = 2 * p - h
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        in_window = (hm >= 585) & (hm <= 660)
        return in_window & (df["l"] <= s1) & (df["c"] > s1) & (df["c"] > df["o"])
