from lab.plugin import Strategy


class Plugin(Strategy):
    name = "friday_expiry_drop_bounce_1h"
    hypothesis = ("Crypto options expire weekly on Friday 08:00 UTC. Dealers who hedged strikes near spot are unwound "
                  "after the print, so pinned selling pressure leaves the market. A Friday morning that already fell more "
                  "than 3% over 24 hours, followed by a green 09:00 UTC bar, should bounce into the afternoon as that "
                  "hedging flow is gone. A 4% target clears the 0.6% round-trip cost.")
    source = "own idea: weekly options-expiry unwind (Friday 08:00 UTC) as a time-of-week seasonality"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.025, 0.04, 12

    def entries(self, df):
        ret24 = df["c"] / df["c"].shift(24) - 1
        friday_9 = (df.index.dayofweek == 4) & (df.index.hour == 9)
        return friday_9 & (ret24 < -0.03) & (df["c"] > df["o"])
