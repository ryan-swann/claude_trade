from lab.plugin import Strategy


class Plugin(Strategy):
    name = "breakout_retest_4h"
    hypothesis = ('A 4-hour close above the prior 30-bar high (5-day breakout) turns that old high into support; when price '
                  'comes back to within 0.5% of it within the next 6 bars and a green bar closes back above it, the level is '
                  'holding and buyers who missed the breakout enter. Failed breakouts never retest from above, so the retest '
                  'filters them out and the 3% stop is tight enough to pay the 0.6% round-trip cost.')
    source = "trading folklore (breakout retest); Narang trend filter; not in docs/strategy-ideas.md"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 12

    def entries(self, df):
        hi = df["h"].rolling(30).max().shift(1)
        brk = df["c"] > hi
        lvl = hi.where(brk).ffill(limit=6)
        retest = (~brk) & lvl.notna() & (df["l"] <= lvl * 1.005) & (df["c"] > lvl) & (df["c"] > df["o"])
        return retest & ~retest.shift(1, fill_value=False)
