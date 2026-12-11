from lab.plugin import Strategy


class Plugin(Strategy):
    name = "monday_flush_reversal_long"
    hypothesis = ("Weekend news and headlines push Monday's opening prices down, but the weekend's information is "
                  "mostly absorbed by the first hour. A stock still more than 1% below Friday's close at 10:00 ET "
                  "that prints a green 15-minute bar has seen its forced weekend sellers finish, and the bounce "
                  "should clear the 0.10% round-trip stock cost.")
    source = "own idea: day-of-week seasonality (Monday weekend-gap flush), Paleologo microstructure"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        g = df.groupby("session")
        prev_c = df["session"].map(g["c"].last().shift(1))
        ix = df.index.tz_convert("America/New_York")
        mon_ten = (ix.dayofweek == 0) & (ix.hour == 10) & (ix.minute == 0)
        return mon_ten & (df["c"] < prev_c * 0.99) & (df["c"] > df["o"])
