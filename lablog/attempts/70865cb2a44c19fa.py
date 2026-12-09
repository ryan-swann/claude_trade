from lab.plugin import Strategy


class Plugin(Strategy):
    name = "volume_climax_reversal_long"
    hypothesis = ("A 5-minute red bar on more than 3x recent average volume that undercuts the prior hour's low "
                  "but closes in the upper half of its range is seller exhaustion: forced sellers have been "
                  "absorbed, so the stop-run reverts. Costs of 0.10% round trip are small against a 1% target.")
    source = "Wyckoff selling climax; Paleologo microstructure (liquidity absorption); not in docs/strategy-ideas.md"
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 24

    def entries(self, df):
        avg_vol = df["v"].rolling(60).mean()
        red = df["c"] < df["o"]
        climax = df["v"] > 3 * avg_vol
        prior_low = df["l"].shift(1).rolling(12).min()
        undercut = df["l"] < prior_low
        rng = (df["h"] - df["l"]).replace(0, float("nan"))
        upper_half = (df["c"] - df["l"]) >= 0.5 * rng
        return (red & climax & undercut & upper_half).fillna(False)
