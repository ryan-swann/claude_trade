from lab.plugin import Strategy


class Plugin(Strategy):
    name = "ma_quiet_pullback_reclaim_4h"
    hypothesis = ("In a 4-hour uptrend (close above its 100-bar mean and that mean rising), a bar that dips to the 20-bar mean "
                  "and closes back above it on a green bar is a trend pullback that buyers defend. v2 adds that the pullback "
                  "bar trades below its 20-bar mean volume, so sellers are exhausted rather than a breakdown in progress.")
    source = "Narang trend pullbacks; docs/strategy-ideas.md C2 family (pullback inside an uptrend, moving-average version)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        c, o, l, v = df["c"], df["o"], df["l"], df["v"]
        m20 = c.rolling(20).mean()
        m100 = c.rolling(100).mean()
        uptrend = (c > m100) & (m100 > m100.shift(10))
        touch = l <= m20
        reclaim = (c > m20) & (c > o)
        quiet = v < v.rolling(20).mean()
        cond = uptrend & touch & reclaim & quiet
        return cond & ~cond.shift(1, fill_value=False)
