from lab.plugin import Strategy


class Plugin(Strategy):
    name = "vwap_trend_pullback_15m"
    hypothesis = ('v1 stock long: on a trend day (up more than 0.75% from the open and above session VWAP), a 15Min bar '
                  'pulls back to touch VWAP but holds it (low within 0.1% of VWAP, close above VWAP) and closes green. '
                  'Institutions benchmark to VWAP and add on the test, so the trend should resume; entries 10:30 to 2:00 ET.')
    source = "Narang (VWAP benchmarking); docs/strategy-ideas.md S1 family, trend-day support angle"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        s = df["session"]
        o = df["o"].groupby(s).transform("first")
        tp = (df["h"] + df["l"] + df["c"]) / 3
        vwap = (tp * df["v"]).groupby(s).cumsum() / df["v"].groupby(s).cumsum()
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        trend_day = df["c"] > o * 1.0075
        held = (df["l"] <= vwap * 1.001) & (df["c"] > vwap)
        green = df["c"] > df["o"]
        return trend_day & held & green & (hm >= 630) & (hm <= 840)
