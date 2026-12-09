from lab.plugin import Strategy


class Plugin(Strategy):
    name = "late_volume_surge_long"
    hypothesis = ("Late-session volume surges with a green close above session VWAP reveal institutional buying "
                  "into the close (MOC and rebalance demand); the stock drifts a little further the next hour, "
                  "so a 1% target clears the 0.10% round-trip stock cost.")
    source = "Narang, data-driven alphas (volume spikes); closing-auction flow literature"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 6

    def entries(self, df):
        tp = (df["h"] + df["l"] + df["c"]) / 3
        pv = (tp * df["v"]).groupby(df["session"]).cumsum()
        vol = df["v"].groupby(df["session"]).cumsum()
        vwap = pv / vol
        avg_vol = df["v"].rolling(20).mean()
        surge = df["v"] > 2.5 * avg_vol
        green = df["c"] > df["o"]
        above = df["c"] > vwap
        hour = df.index.tz_convert("America/New_York").hour
        late = (hour >= 14) & (hour <= 15)
        return surge & green & above & late
