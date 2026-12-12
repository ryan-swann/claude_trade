import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "morning_low_retest_hold_15m"
    hypothesis = ("v2 of v1 (v1 was -0.11%/trade): a stock that sold off more than 2% from its open before 11:00 ET "
                  "has set a low that many sellers and buyers watch, and a deeper selloff means more forced selling "
                  "to absorb. When price comes back to within 0.2% of that morning low after 11:00 and a green bar "
                  "closes back above it, the retest held (a double bottom), and a rebound should cover the 0.10% "
                  "round-trip cost on a wider 2% target.")
    source = "own idea: double-bottom / support retest on intraday swing lows; new angle vs first_hour_midpoint_hold and round_number_hold"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 12

    def entries(self, df):
        ix = df.index.tz_convert("America/New_York")
        hm = pd.Series(ix.hour * 60 + ix.minute, index=df.index)
        sess = df["session"]
        morning_low = df["l"].where(hm < 660).groupby(sess).transform("min")
        day_open = df.groupby("session")["o"].transform("first")
        sold_off = morning_low < day_open * 0.98
        near_low = df["l"] <= morning_low * 1.002
        held = df["c"] > morning_low * 1.002
        trig = (hm >= 660) & (hm <= 870) & sold_off & near_low & held & (df["c"] > df["o"])
        first = trig.astype(int).groupby(sess).cumsum() == 1
        return trig & first
