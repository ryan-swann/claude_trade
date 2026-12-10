import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "prior_day_high_break_15m"
    hypothesis = ("A stock that trades above the prior session's high after 10:00 ET, while it is already up more "
                  "than 0.3% from today's open and the bar is green, has shown demand that clears yesterday's supply "
                  "zone; that level is watched by many traders and buyers chasing it add to the move. The day-level "
                  "reference is different from the opening-range breakout and the 15-minute close should absorb the "
                  "5 basis points of stock costs per side with a 1.5% target.")
    source = "trading folklore (prior-day high breakout); docs/strategy-ideas.md S12 family (intraday range breakout)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        day_high = df.groupby("session")["h"].max()
        prev_high = df["session"].map(day_high.shift(1))
        sess_open = df.groupby("session")["o"].transform("first")
        hour_et = pd.Series(df.index.tz_convert("America/New_York").hour, index=df.index)
        c = df["c"]
        cond = ((c > prev_high) & (c > sess_open * 1.003) & (c > df["o"]) & (hour_et >= 10)).fillna(False)
        return cond & ~cond.shift(1, fill_value=False)
