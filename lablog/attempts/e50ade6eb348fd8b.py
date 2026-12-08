import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "prior_close_strength_15m"
    asset = "stock"
    side = "long"
    hypothesis = ('A stock that closed in the top 10% of its prior session range (close-location value above 0.9) shows '
                  'buying that carries into the next session; long at 10:00 ET when it trades above today\'s open, '
                  'exit at a 1.5% target, 1% stop or the close. Close-location is a different family from the opening-range and VWAP ideas.')
    source = "close-location value (Aronson, Evidence-Based Technical Analysis); new idea, not in docs/strategy-ideas.md"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 24

    def entries(self, df):
        et = df.index.tz_convert("America/New_York")
        hm = et.hour * 60 + et.minute
        # prior-session stats only (no lookahead): daily high, low, close per session, shifted one session back
        d = df.groupby("session").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
        clv = (d["c"] - d["l"]) / (d["h"] - d["l"]).replace(0, np.nan)
        prev_clv = df["session"].map(clv.shift(1))
        today_open = df.groupby("session")["o"].transform("first")
        at_ten = (hm >= 600) & (hm < 615)
        cond = at_ten & (prev_clv > 0.9) & (df["c"] > today_open)
        return cond.fillna(False)
