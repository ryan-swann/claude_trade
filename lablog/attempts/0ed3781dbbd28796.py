from lab.plugin import Strategy


class Plugin(Strategy):
    name = "round_number_hold_15m"
    hypothesis = ("Stock limit orders cluster at whole-dollar and five-dollar prices, so a round level acts as support: "
                  "a 15Min bar that dips to just above the round level below its open and closes green back above "
                  "it, 10:00-2:30 ET, should bounce more than random entries, and a 1.5% target clears the 0.10% stock round trip.")
    source = "limit-order clustering at round prices (microstructure literature); new family: round-number support"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        o = df["o"]
        step = (o >= 100).map({True: 5.0, False: 1.0})
        level = (o // step) * step
        touch = (df["l"] >= level * 0.999) & (df["l"] <= level * 1.002)
        green = (df["c"] > o) & (df["c"] > level * 1.002)
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return touch & green & (hm >= 600) & (hm <= 870)
