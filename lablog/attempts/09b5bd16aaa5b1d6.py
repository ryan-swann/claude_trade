import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "late_selloff_bounce"
    hypothesis = ("A stock down more than 1.5% on the day at 2:30 PM that prints its first green 5-minute bar is "
                  "bought by closing-auction and end-of-day rebalancing demand, so a quick bounce into the close is more likely than not.")
    source = "intraday end-of-day flow literature (closing auction demand); docs/strategy-ideas.md S8 mirror (weakness side)"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 12

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day_open = df["o"].groupby(df["session"]).transform("first")
        down_day = df["c"] < day_open * 0.985
        green = df["c"] > df["o"]
        return (hm == 870) & down_day & green
