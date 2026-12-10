import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "close_location_carry_long"
    hypothesis = ("A large cap that closes in the top 10% of its own session range has absorbed buying into the "
                  "close, and the next morning's flow (overnight holders, funds that buy at the open) tends to "
                  "carry that strength. Only take it when today's open is within 0.5% of yesterday's close, so "
                  "the signal is the close location itself and not a gap. A 1% target clears the 0.10% round-trip "
                  "stock cost with room to spare, and a 1% stop caps the damage when the carry fails.")
    source = "close-location-value literature (Narang, close-location in equities); own angle: prior-session close, not the breakout"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 20

    def entries(self, df):
        g = df.groupby("session")
        hi = g["h"].max()
        lo = g["l"].min()
        cl = g["c"].last()
        rng = (hi - lo).replace(0, float("nan"))
        clv = ((cl - lo) / rng).shift(1)           # yesterday's close location, known before today
        prev_close = cl.shift(1)
        today_open = g["o"].first()
        s_clv = df["session"].map(clv)
        s_gap = df["session"].map(today_open / prev_close - 1)
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return (s_clv >= 0.9) & (s_gap.abs() < 0.005) & (hm == 585) & (df["c"] > df["o"])
