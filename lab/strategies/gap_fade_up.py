import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "gap_fade_up"
    hypothesis = ('Mirror of gap_fade_down: overnight gaps up of more than 2% partially fill; if the first 15 minutes make no new high above the opening bar, buyers are spent. Short at 9:45.')
    source = "Paleologo, microstructure; docs/strategy-ideas.md S4"
    asset = "stock"
    side = "short"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.015, 0.015, 72

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        closes = df["c"].groupby(day).last()
        prev_close = day.map(closes.shift(1))
        day_open = df["o"].groupby(day).transform("first")
        first_high = df["h"].groupby(day).transform("first")
        held = df["h"].groupby(day).cummax() <= first_high
        return (hm == 580) & (day_open > prev_close * 1.02) & held
