import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "mtf_gated_breakout_15m"
    hypothesis = ("A 15-minute green close above the prior 4 hours' high is a short-horizon breakout that only has "
                  "follow-through when the 4-hour trend is up, since in a 4-hour downtrend those breaks are sold into "
                  "by the larger timeframe's sellers; the 4-hour gate is taken from completed 4-hour bars only, so there "
                  "is no lookahead, and a 4% target is needed to clear the 0.6% round trip.")
    source = "multi-timeframe filter family (4-hour trend gating 15-minute entries), docs/strategy-ideas.md crypto families"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 96

    def entries(self, df):
        c = df["c"]
        h4 = c.resample("4h").last()
        gate = (h4 > h4.rolling(50).mean()).shift(1, fill_value=False)
        gate = gate.reindex(df.index, method="ffill").fillna(False).astype(bool)
        brk = c > df["h"].shift(1).rolling(16).max()
        return gate & brk & (c > df["o"])
