from lab.plugin import Strategy


class Plugin(Strategy):
    name = "big_gap_noon_hold_long"
    hypothesis = ("A large cap that gaps up more than 4% (usually earnings or major news) and still trades above "
                  "its open at noon has absorbed the profit taking; institutions that must reposition keep "
                  "buying into the close, a post-announcement drift that easily covers 0.10% costs.")
    source = "post-earnings drift literature; later and larger than the backlog gap_and_go, no range breakout"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 16

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        prev_close = df["session"].map(g["c"].last().shift(1))
        ix = df.index.tz_convert("America/New_York")
        noon = (ix.hour == 11) & (ix.minute == 45)
        return (o / prev_close - 1 > 0.04) & (df["c"] > o) & noon
