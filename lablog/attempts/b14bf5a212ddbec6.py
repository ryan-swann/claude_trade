from lab.plugin import Strategy


class Plugin(Strategy):
    name = "nr8_breakout_15m"
    hypothesis = ("Intraday volatility compression precedes expansion: when a 15Min bar has the narrowest range "
                  "of the last 8 bars and the next bar closes above the high of the 7 bars before it, large caps "
                  "tend to keep moving in that direction, since the compression means few orders were resting "
                  "and a breakout meets thin supply, enough to beat 0.10% round-trip stock costs.")
    source = "Toby Crabel, narrow range (NR7/NR8) breakout, Day Trading with Short Term Price Patterns; trading folklore"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 8

    def entries(self, df):
        rng = df["h"] - df["l"]
        narrowest = rng.shift(1) <= rng.shift(1).rolling(8).min()
        prior_high = df["h"].shift(2).rolling(7).max()
        same_session = df["session"] == df["session"].shift(8)
        return narrowest & (df["c"] > prior_high) & same_session
