from lab.plugin import Strategy


class Plugin(Strategy):
    name = "flat_tape_band_snapback_long"
    hypothesis = ("In a choppy, range-bound stretch of the session (efficiency ratio under 0.3 over 20 bars), a 15Min bar "
                  "that closes more than 2 standard deviations below its 20-bar mean is an overshoot with no trend behind it. "
                  "Market makers and liquidity providers lean against it, so the next green bar snaps back toward the mean "
                  "more often than random entries would.")
    source = "Wilmott, mean reversion in range-bound regimes; Paleologo, microstructure"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.008, 0.008, 8

    def entries(self, df):
        c = df["c"]
        mean = c.rolling(20).mean()
        sd = c.rolling(20).std()
        path = c.diff().abs().rolling(20).sum()
        er = (c - c.shift(20)).abs() / path
        dip = (c < mean - 2 * sd) & (er < 0.3)
        return (dip.shift(1).fillna(False).astype(bool)) & (c > df["o"])
