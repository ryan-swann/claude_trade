import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "stock_squeeze_band_break_15m"
    hypothesis = ("Large-cap stocks whose 15-minute Bollinger bandwidth (20 bars, 2 sd) sits in its lowest 10% of the "
                  "last 100 bars are coiling; a green bar closing above the upper band in mid-session marks the "
                  "expansion, and the move should run past the 0.10% round-trip stock cost, unlike the reversal and gap ideas already tested.")
    source = "volatility compression then expansion (Wilmott, volatility; crypto family C5 ported to stocks)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 16

    def entries(self, df):
        c = df["c"]
        m = c.rolling(20).mean()
        sd = c.rolling(20).std()
        bw = 4 * sd / m                      # (upper - lower) / middle
        squeeze = bw <= bw.rolling(100).quantile(0.10)
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return (squeeze.shift(1).fillna(False).astype(bool)
                & (c > m + 2 * sd) & (c > df["o"])
                & (hm >= 600) & (hm <= 870))
