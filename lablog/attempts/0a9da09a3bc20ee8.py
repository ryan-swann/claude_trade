from lab.plugin import Strategy


class Plugin(Strategy):
    name = "htf_gated_breakout_1h"
    hypothesis = ("Hourly breakouts to a new 12-hour closing high only count when the 4-hour trend is up (last completed "
                  "4H close above its 20-bar mean, about 3 days). Higher-timeframe trend filters the chop that makes "
                  "short breakouts fail, so the breakouts that remain carry the 6% target after 0.6% round-trip costs.")
    source = "multi-timeframe filter family (docs/strategy-ideas.md, Narang trend); new combination"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 48

    def entries(self, df):
        c = df["c"]
        h4 = c.resample("4h").last()
        gate4 = (h4 > h4.rolling(20).mean()).shift(1, fill_value=False)   # only completed 4H bars
        gate = gate4.reindex(c.index, method="ffill").fillna(False).astype(bool)
        brk = c > c.shift(1).rolling(12).max()
        cond = gate & brk
        return cond & ~cond.shift(1, fill_value=False)
