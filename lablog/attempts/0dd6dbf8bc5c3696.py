import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "first_hour_range_expansion"
    hypothesis = ("When a stock's first-hour range is more than 1.5x its 20-session average and the 10:25 close sits in "
                  "the top quarter of that range, the morning move is information-driven and buyers keep control into "
                  "the afternoon; a 1% stop and 1.5% target capture the drift.")
    source = "Gao, Han, Li, Zhou (2018) intraday momentum; Narang volatility regimes; docs/strategy-ideas.md S9 (new angle: range expansion, not direction)"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 24

    def entries(self, df):
        et = df.index.tz_convert("America/New_York")
        mins = et.hour * 60 + et.minute
        s = df["session"]
        first = (mins >= 570) & (mins <= 625)          # 9:30 through the 10:25 bar (closes 10:30)
        hi = df["h"].where(first).groupby(s).max()
        lo = df["l"].where(first).groupby(s).min()
        rng = hi - lo
        avg = rng.rolling(20).mean().shift(1)           # prior 20 sessions only
        r_now = s.map(rng)
        a_now = s.map(avg)
        lo_now = s.map(lo)
        trig = (mins == 625) & (r_now > 1.5 * a_now) & (df["c"] >= lo_now + 0.75 * r_now)
        return trig.fillna(False)
