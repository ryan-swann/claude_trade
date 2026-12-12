from lab.plugin import Strategy


class Plugin(Strategy):
    name = "session_low_volume_divergence_long"
    hypothesis = ("When a large cap sets a new session low on a bar whose volume is under half the volume of the bar that set "
                  "the previous session low, and then closes green in the upper half of its range, selling has dried up "
                  "(no-supply test). The lower low on lighter volume is a divergence: the sellers are exhausted, so the "
                  "stock tends to bounce intraday. Unlike rsi_washout_turn_4h or the oscillator divergences, it uses raw "
                  "volume at price extremes only.")
    source = "own idea: Wyckoff no-supply test, volume divergence at a new session low"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 12

    def entries(self, df):
        g = df.groupby("session")
        prior_min = g["l"].cummin().groupby(df["session"]).shift(1)
        newlow = df["l"] < prior_min
        last_low_vol = df["v"].where(newlow).groupby(df["session"]).ffill()
        prev_low_vol = last_low_vol.groupby(df["session"]).shift(1)
        upper_half = df["c"] > df["l"] + 0.5 * (df["h"] - df["l"])
        return newlow & (df["v"] < 0.5 * prev_low_vol) & (df["c"] > df["o"]) & upper_half
