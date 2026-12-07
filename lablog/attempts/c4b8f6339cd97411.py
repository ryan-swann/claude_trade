import pandas as pd

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "prior_day_low_reclaim"
    hypothesis = ("Stock trades below the prior session's low (stops and resting bids cluster there) and then a "
                  "15Min bar closes back above that level with a green body: failed breakdowns trap sellers, so the "
                  "first reclaim between 10:00 and 12:00 ET tends to run up to a 2% target before costs.")
    source = "trading folklore: prior-day support levels; failed-breakdown reversal (Paleologo, microstructure)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 16

    def entries(self, df):
        sess = df["session"]
        prior_low = sess.map(df.groupby("session")["l"].min().shift(1))
        broke = (df["l"] < prior_low).astype(int)
        broke_before = broke.groupby(sess).cumsum().groupby(sess).shift(1).fillna(0) > 0
        hour = df.index.tz_convert("America/New_York").hour
        window = pd.Series((hour >= 10) & (hour < 12), index=df.index)
        reclaim = (df["c"] > prior_low) & (df["c"] > df["o"]) & broke_before & window
        return reclaim & (reclaim.astype(int).groupby(sess).cumsum() == 1)
