import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "turn_of_month_open_long"
    hypothesis = ("Turn-of-month inflows (payroll and pension contributions, index rebalancing) lift US large caps "
                  "in the first session of each calendar month; a long bought at the 9:45 ET bar of that session and "
                  "held for a 1% stop, 1.5% target or 5 hours should keep a day's worth of that drift above 0.10% round-trip cost.")
    source = "turn-of-month effect (Ariel 1987; Lakonishok and Smidt 1988); docs/strategy-ideas.md seasonality, stock side"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 20

    def entries(self, df):
        month = pd.to_datetime(df["session"]).dt.to_period("M")
        day_month = pd.Series(month.values, index=df["session"].values).groupby(level=0).first()
        first_day = day_month != day_month.shift(1)
        is_first = df["session"].map(first_day).fillna(False).astype(bool)
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return is_first & (hm == 585)
