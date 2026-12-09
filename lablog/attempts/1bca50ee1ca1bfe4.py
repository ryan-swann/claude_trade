import pandas as pd

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "vwap_reclaim_after_selloff_15m"
    hypothesis = ("A large cap that is down more than 1% from its open at midday and then closes a green 15-minute bar back "
                  "above session VWAP shows buyers absorbing supply; buy-side desks benchmarked to VWAP buy below it, so the "
                  "reclaim should carry for a couple of hours, enough to clear 0.10% stock costs.")
    source = "Narang (VWAP benchmarking); mirror of backlog S1 (VWAP reversion) for a downtrend reclaim, not an uptrend pullback"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.008, 0.012, 8

    def entries(self, df):
        pv = (df["c"] * df["v"]).groupby(df["session"]).cumsum()
        vol = df["v"].groupby(df["session"]).cumsum()
        vwap = pv / vol
        day_open = df["o"].groupby(df["session"]).transform("first")
        et = df.index.tz_convert("America/New_York")
        minutes = pd.Series(et.hour * 60 + et.minute, index=df.index)
        midday = (minutes >= 720) & (minutes <= 870)
        down = df["c"] < day_open * 0.99
        reclaim = (df["c"] > vwap) & (df["c"].shift(1) <= vwap.shift(1))
        green = df["c"] > df["o"]
        return midday & down & reclaim & green
