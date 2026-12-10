import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "keltner_lower_reversion_15m"
    hypothesis = ("A 15Min bar that closes below the lower Keltner band (20-bar EMA minus 2 ATR(14)) but closes green "
                  "is a volatility-scaled overshoot in a liquid large cap; the reversion toward the EMA should pay more than the 0.10% round trip, "
                  "unlike the fixed-percent VWAP band in S1.")
    source = "Keltner channel reversion (ATR-scaled bands); docs/strategy-ideas.md S1 family, ATR-scaled variant"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 8

    def entries(self, df):
        c, h, l, o = df["c"], df["h"], df["l"], df["o"]
        ema = c.ewm(span=20, adjust=False).mean()
        prev_c = c.shift(1)
        tr = pd.concat([h - l, (h - prev_c).abs(), (l - prev_c).abs()], axis=1).max(axis=1)
        atr = tr.rolling(14).mean()
        lower = ema - 2 * atr
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return (c < lower) & (c > o) & (hm >= 600) & (hm <= 900)
