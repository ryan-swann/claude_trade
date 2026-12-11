from lab.plugin import Strategy


class Plugin(Strategy):
    name = "up_volume_dominance_15m"
    hypothesis = ("When volume on green 15Min bars outweighs volume on red bars roughly 2 to 1 over the last two hours "
                  "and price sits above session VWAP, the buying is persistent accumulation that keeps lifting the "
                  "price, so a long entry should beat random entries after 0.10% round-trip stock costs.")
    source = "Paleologo, order-flow imbalance (docs/books/paleologo index)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        green = df["c"] > df["o"]
        red = df["c"] < df["o"]
        up_vol = df["v"].where(green, 0.0).rolling(8).sum()
        down_vol = df["v"].where(red, 0.0).rolling(8).sum()
        pv_cum = (df["c"] * df["v"]).groupby(df["session"]).cumsum()
        v_cum = df["v"].groupby(df["session"]).cumsum()
        vwap = pv_cum / v_cum
        full_window = df.groupby("session").cumcount() >= 7
        return green & full_window & (up_vol > 2 * down_vol) & (df["c"] > vwap)
