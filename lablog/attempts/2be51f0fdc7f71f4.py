import numpy as np
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "gap_fade_down"
    hypothesis = ('Overnight gaps down of more than 2% partially fill as liquidity returns; if the first 15 minutes make no new low below the opening bar, sellers are spent. Enter at 9:45.')
    source = "Paleologo, microstructure; docs/strategy-ideas.md S3"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.015, 0.015, 72

    def entries(self, df):
        t = df.index.tz_convert("America/New_York")
        hm = pd.Series(t.hour * 60 + t.minute, index=df.index)
        day = df["session"]
        closes = df["c"].groupby(day).last()
        prev_close = day.map(closes.shift(1))
        day_open = df["o"].groupby(day).transform("first")
        first_low = df["l"].groupby(day).transform("first")
        held = df["l"].groupby(day).cummin() >= first_low
        return (hm == 580) & (day_open < prev_close * 0.98) & held
