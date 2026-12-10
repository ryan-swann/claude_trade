from lab.plugin import Strategy


class Plugin(Strategy):
    name = "deep_intraday_washout_long"
    hypothesis = ("A large cap down more than 4% from its own open is being sold by stops and forced risk cuts; "
                  "the first bar that closes above the previous bar's high marks that supply running out, and a "
                  "partial bounce into the close is far bigger than the 0.10% round trip.")
    source = "own idea; the shallow 1% session_low_zone_reversal failed, this needs a much deeper washout and a turn bar"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 24

    def entries(self, df):
        o = df.groupby("session")["o"].transform("first")
        turn = (df["c"] > df.groupby("session")["h"].shift(1)) & (df["c"] > df["o"])
        sig = turn & (df["c"] / o - 1 < -0.04)
        return sig & (sig.astype(int).groupby(df["session"]).cumsum() == 1)
