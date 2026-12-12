from lab.plugin import Strategy


class Plugin(Strategy):
    name = "late_weak_day_volume_bid_15m"
    hypothesis = ("On a stock that is down more than 1% from its open at 2 PM ET, a 2:30 PM bar that closes near its high "
                  "on above-average volume marks buyers absorbing the day's selling into the close, when benchmark and "
                  "rebalancing flows need to buy. Those bids tend to carry into the next hour; the edge is intraday, so it "
                  "can survive 0.05% stock costs.")
    source = "own idea: closing-hour absorption; intraday momentum literature (Gao et al.) for the late-day flow"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 4

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        ix = df.index.tz_convert("America/New_York")
        bar_230 = (ix.hour == 14) & (ix.minute == 30)
        weak_day = df["c"].shift(1) < o * 0.99
        heavy = df["v"] > 1.5 * df["v"].rolling(20).mean()
        green = df["c"] > df["o"]
        top_third = (df["c"] - df["l"]) >= 0.7 * (df["h"] - df["l"])
        return bar_230 & weak_day & heavy & green & top_third
