import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "us_open_shock_reversal_1h"
    hypothesis = ('Crypto liquidity thins and gets forced around the US cash open (13:30 UTC): a 1H bar in the 13:00 UTC hour '
                  'whose range is more than 2x its 24-bar mean range and that closes in the bottom 20% of its range is a '
                  'liquidation or stop-run flush, and the rebound after it should beat the 0.60% round-trip costs.')
    source = "docs/strategy-ideas.md crypto seasonality (C3 family, time-of-day); Paleologo liquidity notes"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.05, 12

    def entries(self, df):
        rng = df["h"] - df["l"]
        pos = (df["c"] - df["l"]) / rng.replace(0, float("nan"))
        shock = rng > 2 * rng.rolling(24).mean()
        flush = pos < 0.2
        at_open = pd.Series(df.index.hour == 13, index=df.index)
        return at_open & shock & flush
