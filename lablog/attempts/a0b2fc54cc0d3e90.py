import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "funding_window_dip_1h"
    hypothesis = ("Perpetual-futures funding settles at 16:00 UTC. Leveraged longs that have been bled by an 8-hour "
                  "selloff into the settlement are forced to decide before it, and a green 16:00 UTC bar after a drop of "
                  "more than 3% over the prior 8 hours marks dip buyers stepping in once the funding print is out. "
                  "A 5% target clears the 0.6% round trip; a time-of-day trigger is not a price-pattern rule that was "
                  "already tried.")
    source = "own idea: perp funding-settlement schedule (00/08/16 UTC) as a time-of-day trigger on a shock"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.05, 12

    def entries(self, df):
        ret8 = df["c"] / df["c"].shift(8) - 1
        at_settle = pd.Series(df.index.hour == 16, index=df.index)
        return at_settle & (ret8 < -0.03) & (df["c"] > df["o"])
