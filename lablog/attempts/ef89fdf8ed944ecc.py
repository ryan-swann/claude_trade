from lab.plugin import Strategy


class Plugin(Strategy):
    name = "stock_vwap_trend_pullback_15m"
    hypothesis = ("On a session that is already up more than 1% from its open, institutions benchmarked to VWAP "
                  "defend the session VWAP on pullbacks. A green 15-minute bar that dips to within 0.1% of VWAP "
                  "and closes back above it marks that bid, and the trend continues into the afternoon, "
                  "clearing the 0.10% round trip. Not an opening-range breakout: it needs an established trend "
                  "and an entry on a retest.")
    source = "own idea: intraday trend-day pullback to VWAP (Narang VWAP benchmarking; Gao et al. intraday momentum)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 12

    def entries(self, df):
        g = df.groupby("session")
        tp = (df["h"] + df["l"] + df["c"]) / 3
        vwap = (tp * df["v"]).groupby(df["session"]).cumsum() / df["v"].groupby(df["session"]).cumsum()
        day_open = g["o"].transform("first")
        ix = df.index.tz_convert("America/New_York")
        mins = ix.hour * 60 + ix.minute
        in_window = (mins >= 630) & (mins <= 870)  # 10:30 AM to 2:30 PM ET
        trend = df["c"] > day_open * 1.01
        dip = df["l"] <= vwap * 1.001
        reclaim = (df["c"] > vwap) & (df["c"] > df["o"])
        return trend & dip & reclaim & in_window
