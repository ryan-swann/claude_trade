from lab.plugin import Strategy


class Plugin(Strategy):
    name = "prior_high_first_reclaim_long"
    hypothesis = ("A stock that opens below yesterday's high and spends the morning under it is a stock where sellers "
                  "were in control. When it first closes above that level after 10:00 ET on a green bar, the shorts who "
                  "were defending it cover and momentum traders buy the level break, which carries into the afternoon.")
    source = "trading folklore, prior-day high breakout; Narang, trend-following"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 16

    def entries(self, df):
        g = df.groupby("session")
        prev_h = df["session"].map(g["h"].max().shift(1))
        o = g["o"].transform("first")
        above = df["c"] > prev_h
        first_cross = above & (above.groupby(df["session"]).cumsum() == 1)
        ix = df.index.tz_convert("America/New_York")
        after_ten = (ix.hour >= 10)
        return first_cross.shift(1).fillna(False).astype(bool) & (o < prev_h) & after_ten & (df["c"] > df["o"])
