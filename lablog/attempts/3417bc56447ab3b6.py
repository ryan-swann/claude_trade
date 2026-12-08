import pandas as pd

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "first_hour_high_fade_short"
    hypothesis = ("After 10:30 ET, when price rallies back to the 9:30-10:30 high without having broken above it, "
                  "that high is overhead supply (early longs wanting out, short sellers defending it); a red "
                  "15Min bar there means sellers are winning, and the stock tends to fall back before the close.")
    source = "trading folklore (opening-range resistance); distinct from orb_fail_reversal, which needs a breakout first"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        minutes = pd.Series(df.index.tz_convert("America/New_York").hour * 60
                            + df.index.tz_convert("America/New_York").minute, index=df.index)
        first_high = df["h"].where((minutes >= 570) & (minutes < 630)).groupby(df["session"]).transform("max")
        session_high = df["h"].groupby(df["session"]).cummax()
        touch = df["h"] >= first_high * 0.998
        no_breakout = session_high <= first_high * 1.002
        red = df["c"] < df["o"]
        return (minutes >= 630) & touch & no_breakout & red
