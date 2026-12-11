from lab.plugin import Strategy


class Plugin(Strategy):
    name = "shock_bar_reversion_long"
    hypothesis = ("A single 15-minute fall of more than 2.5% on triple volume in a large cap is mostly urgent "
                  "liquidation that overshoots the information in it; buying the next bar earns the "
                  "liquidity-provision rebound.")
    source = "own idea: liquidity shock reversal, docs/books Paleologo (market impact decay)"
    asset = "stock"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.03, 16

    def entries(self, df):
        ix = df.index.tz_convert("America/New_York")
        vol = df["v"] > 3 * df["v"].rolling(130).mean().shift(1)
        return (df["c"] / df["o"] - 1 < -0.025) & vol & (ix.hour >= 10)
