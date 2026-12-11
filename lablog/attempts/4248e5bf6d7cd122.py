import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "vwap_loss_afternoon_short"
    hypothesis = ("A large cap that was at least 0.5% above its session VWAP earlier in the day and then closes a 15Min "
                  "bar below VWAP after 1:00 PM ET has lost the morning's buyers' average cost. Benchmarked desks and "
                  "stop-outs sell into the loss, so the first cross back under VWAP in the afternoon, on a red bar, "
                  "tends to keep falling for about two hours. A 1% stop and 1.5% target clear the 0.1% stock round trip.")
    source = "own idea: short-side afternoon VWAP-loss, a trend-failure check distinct from VWAP reversion (Narang) and the ORB family"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        s = df["session"]
        tp = (df["h"] + df["l"] + df["c"]) / 3
        vwap = (tp * df["v"]).groupby(s).cumsum() / df["v"].groupby(s).cumsum()
        exc = df["c"] / vwap - 1
        peak = exc.groupby(s).cummax().groupby(s).shift(1)
        was_above = peak > 0.005
        ix = df.index.tz_convert("America/New_York")
        after_one = (ix.hour >= 13)
        cross_down = (exc < 0) & (exc.groupby(s).shift(1) >= 0)
        red = df["c"] < df["o"]
        return pd.Series(after_one & was_above & cross_down & red, index=df.index)
