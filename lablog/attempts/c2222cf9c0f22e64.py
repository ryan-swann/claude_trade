import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "uptrend_morning_dip_bounce"
    hypothesis = ('Stocks in a medium-term uptrend (prior close above its 20-session mean) that trade more than 1% below the prior close '
                  'in the first half hour, then print a green 10:00 ET bar, are being sold by intraday flows rather than by a change in the '
                  'trend. Trend holders and dip buyers absorb the selling, so the bounce into the afternoon should exceed the 0.10% round-trip '
                  'stock cost. Not a gap fade (no gap-size condition) and not a volume-based dip: the filter is trend plus a bullish 10:00 bar.')
    source = "docs/strategy-ideas.md S13-style quiet-drop family, new angle: trend filter on an intraday dip; Narang trend/mean-reversion split"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 20

    def entries(self, df):
        g = df.groupby("session")
        daily = g["c"].last()
        trend_daily = daily.shift(1) > daily.rolling(20).mean().shift(1)
        prior_close = df["session"].map(daily.shift(1))
        uptrend = df["session"].map(trend_daily).fillna(False).astype(bool)
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return uptrend & (hm == 600) & (df["c"] < prior_close * 0.99) & (df["c"] > df["o"])
