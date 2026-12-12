from lab.plugin import Strategy


class Plugin(Strategy):
    name = "close_surge_carry_long"
    hypothesis = ("A late-session surge of volume in the last 15-minute bar, closing green, is inventory being "
                  "absorbed into the close by buyers who need size done (index, fund and MOC flow). The next "
                  "session often keeps the bid, so if the stock is still above its open at 10:00 ET the carry "
                  "continues; the signal is volume-led, not the close's position in the range.")
    source = "own idea: closing-auction volume carry-over; adjacent to close_location_carry_long but uses volume, not range"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.015, 0.025, 12

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        last_bar_vol = g["v"].last()
        mean_vol = g["v"].mean()
        last_green = g["c"].last() > g["o"].last()
        surge_green = (last_bar_vol / mean_vol > 2.0) & last_green
        prev_flag = df["session"].map(surge_green.shift(1)).fillna(False).astype(bool)
        ix = df.index.tz_convert("America/New_York") if df.index.tz is not None else df.index
        ten = (ix.hour == 10) & (ix.minute == 0)
        return prev_flag & ten & (df["c"] > o)
