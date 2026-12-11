import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "trend_gated_range_thrust_1h"
    hypothesis = ("When the completed 4-hour close is above its 50-bar mean (a multi-day uptrend), a 1-hour bar whose range "
                  "is more than 2x the prior 24-bar mean range and that closes green in its top 20% is a demand thrust that "
                  "tends to continue; the same bar in a downtrend is short-covering that fades. A 2% stop and 4% target clear "
                  "the 0.6% round-trip cost.")
    source = "Narang (multi-timeframe filters); docs/strategy-ideas.md (volatility expansion, multi-timeframe families)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 48

    def entries(self, df):
        c, o, h, l = df["c"], df["o"], df["h"], df["l"]
        # 4-hour trend from completed 4-hour buckets only: a bucket's last close is known at its end, so it
        # gates the 1-hour bars that open at or after that end (shift by one bucket, then forward-fill).
        h4 = c.resample("4h", label="left", closed="left").last()
        trend4 = (h4 > h4.rolling(50).mean()).shift(1, fill_value=False)
        gate = trend4.reindex(df.index, method="ffill").fillna(False).astype(bool)
        rng = h - l
        thrust = rng > 2 * rng.shift(1).rolling(24).mean()
        top = (c - l) >= 0.8 * rng
        cond = gate & thrust & top & (c > o)
        return cond & ~cond.shift(1, fill_value=False)
