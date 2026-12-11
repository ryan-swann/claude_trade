import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "afternoon_range_floor_long"
    hypothesis = ("A stock that has traded a wide range (over 1.5% from high to low) since the open but sits in the "
                  "bottom 15% of that range at 2:00 PM ET, on a green bar, is being sold into the afternoon without "
                  "conviction; market makers and dip buyers absorb it and a short bounce into the close follows. "
                  "Small 1% exits suit the 0.05% stock cost.")
    source = "own idea: intraday range-position reversion in the afternoon, distinct from opening-range breakouts"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 8

    def entries(self, df):
        ny = df.index.tz_convert("America/New_York")
        at_2pm = (ny.hour == 14) & (ny.minute == 0)
        grp = df["session"]
        day_hi = df["h"].groupby(grp).cummax()
        day_lo = df["l"].groupby(grp).cummin()
        day_open = df["o"].groupby(grp).transform("first")
        width = (day_hi - day_lo) / day_open
        pos = (df["c"] - day_lo) / (day_hi - day_lo)
        return at_2pm & (width > 0.015) & (pos < 0.15) & (df["c"] > df["o"])
