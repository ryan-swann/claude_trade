import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "utc_day_close_strength_1h"
    hypothesis = ("A UTC day that rallies more than 2% and closes in the top 10% of its own range shows buyers "
                  "still in control into the close; the late-session buying is not yet sold into the next session, "
                  "so the first hours of the following day tend to continue. Enter at the last hourly bar of the day "
                  "(fills at the next open), exit on a 3% stop or a 4% target within 24 hours. The 4% target leaves "
                  "room above the 0.60% round-trip crypto cost. This is a close-location angle, not the up-day "
                  "streak that already failed.")
    source = "close-location-value idea applied to crypto; own angle, distinct from the streak and breakout families"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.04, 24

    def entries(self, df):
        day = df.index.floor("D")
        hi = df["h"].groupby(day).transform("max")
        lo = df["l"].groupby(day).transform("min")
        op = df["o"].groupby(day).transform("first")
        cl = df["c"].groupby(day).transform("last")
        rng = (hi - lo).replace(0, float("nan"))
        clv = (cl - lo) / rng
        day_ret = cl / op - 1
        return (clv >= 0.9) & (day_ret > 0.02) & (df.index.hour == 23)
