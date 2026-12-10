from lab.plugin import Strategy


class Plugin(Strategy):
    name = "opening_wick_hold_15m"
    hypothesis = ("Stock long: when the first 15-minute bar of the session sells off hard but closes near its high "
                  "(lower wick at least 60% of its range, green), the opening low is defended by buyers; "
                  "entering at 10:00 ET while price still holds above that low should carry a 1.5% move "
                  "that clears the 0.10% round-trip stock cost.")
    source = "candlestick rejection / opening-auction absorption; new family, not in docs/strategy-ideas.md"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 16

    def entries(self, df):
        g = df.groupby("session")
        fo = g["o"].transform("first")
        fh = g["h"].transform("first")
        fl = g["l"].transform("first")
        fc = g["c"].transform("first")
        rng = (fh - fl).where(fh > fl)
        lower_wick = (pd_min(fo, fc) - fl) / rng
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        return (lower_wick >= 0.6) & (fc > fo) & (hm == 600) & (df["c"] > fl) & (df["c"] > df["o"])


def pd_min(a, b):
    return a.where(a < b, b)
