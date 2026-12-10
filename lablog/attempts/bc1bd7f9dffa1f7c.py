import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "stock_close_thrust_long_15m"
    hypothesis = ('Three straight 15Min bars that each close in the top 30% of their range, on rising volume, in a stock already up '
                  'more than 0.5% on the session, signal persistent aggressive buying; the buying tends to carry a few more bars '
                  'before liquidity providers fade it, so a 1% target can clear the 0.10% round-trip stock cost.')
    source = "order-flow persistence (Paleologo microstructure); docs/strategy-ideas.md S11 volume-spike angle, but bar-close thrust rather than a single spike"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 8

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        rng = (df["h"] - df["l"]).replace(0, float("nan"))
        top = (df["c"] - df["l"]) / rng >= 0.7
        green = df["c"] > df["o"]
        thrust = top & green
        three = thrust & thrust.shift(1, fill_value=False) & thrust.shift(2, fill_value=False)
        vol_up = (df["v"] > df["v"].shift(1)) & (df["v"].shift(1) > df["v"].shift(2))
        up_day = df["c"] / o - 1 > 0.005
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return three & vol_up & up_day & (hm >= 600) & (hm <= 900)
