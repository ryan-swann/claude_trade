from lab.plugin import Strategy


class Plugin(Strategy):
    name = "open_volume_surge_continuation"
    hypothesis = ("A 9:30 opening 15-minute bar whose volume is at least 2x its 20-session average opening volume, "
                  "and that closes in the top 20% of its range, marks news-driven buying; the flow keeps pushing "
                  "for the next hour, so a long entry at 10:00 that holds above the open should capture it, and the "
                  "0.10% round-trip stock cost is small against a 1.5% target.")
    source = "volume-information literature (Narang); docs/strategy-ideas.md S11 restricted to the opening bar"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        g = df.groupby("session")
        first = g.cumcount() == 0
        fvol = df["v"].where(first).groupby(df["session"]).max()
        ratio = fvol / fvol.shift(1).rolling(20, min_periods=20).mean()
        fo = g["o"].transform("first")
        fh = g["h"].transform("first")
        fl = g["l"].transform("first")
        fc = g["c"].transform("first")
        loc = ((fc - fl) / (fh - fl)).where(fh > fl)
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        surge = df["session"].map(ratio) >= 2
        return surge & (loc >= 0.8) & (hm == 585) & (df["c"] > fo)
