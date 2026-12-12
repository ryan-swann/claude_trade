import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "crypto_pivot_s1_reclaim_1h"
    hypothesis = ("Floor-trader pivot levels from the prior UTC day act as shared support because many discretionary and "
                  "algorithmic traders place bids at S1. A 1H bar that pierces S1 and closes back above it with a green "
                  "body marks a liquidity sweep below a widely watched level; the 3% stop and 6% target are sized so "
                  "the expected reclaim move clears the 0.6% round-trip crypto cost.")
    source = "own idea: floor-trader pivot points (Murphy, Technical Analysis of the Financial Markets), applied to crypto UTC days; not tried in crypto yet (stock pivot_s1_reclaim_15m was)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 24

    def entries(self, df):
        day = df.index.normalize()
        daily = df.groupby(day).agg(h=("h", "max"), l=("l", "min"), c=("c", "last")).shift(1)
        prev = daily.reindex(day)
        s1 = (2 * (prev["h"] + prev["l"] + prev["c"]) / 3 - prev["h"]).to_numpy()
        s1 = pd.Series(s1, index=df.index)
        return (df["l"] < s1) & (df["c"] > s1) & (df["c"] > df["o"]) & s1.notna()
