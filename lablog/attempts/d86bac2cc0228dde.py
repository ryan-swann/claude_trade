from lab.plugin import Strategy


class Plugin(Strategy):
    name = "inside_bar_break_long_15m"
    hypothesis = ("Two bars of compression: a 15Min bar that sits entirely inside the prior bar's range is a "
                  "pause in which sellers and buyers agree on price. When the next bar closes above the "
                  "mother bar's high during an up-day (above the open by 0.3%), the stop-run and short-covering "
                  "above the range carry the move, which is larger than the 0.10% stock round trip. Only "
                  "10:00 AM to 2:00 PM ET, so the open's noise and the close's auction are excluded.")
    source = "price-action inside-bar pattern (classic chart pattern); own idea, distinct from ORB and VWAP families"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 12

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        hm = ix.hour * 60 + ix.minute
        h2 = df["h"].shift(2)
        l2 = df["l"].shift(2)
        h1 = df["h"].shift(1)
        l1 = df["l"].shift(1)
        inside = (h1 <= h2) & (l1 >= l2)
        breakout = df["c"] > h2
        up_day = df["c"] > o * 1.003
        window = (hm >= 600) & (hm <= 840)
        return inside & breakout & up_day & window
