from lab.plugin import Strategy


class Plugin(Strategy):
    name = "rvol_climax_fade_15m"
    hypothesis = ("A 15-minute bar in the middle of the session that falls 0.8% or more on volume over 3x the "
                  "average for that same clock time (prior 10 sessions) is forced or liquidity-driven selling "
                  "with no news behind it. Normalising volume to the clock time means the open and the close "
                  "do not count as climaxes. If the bar closes in its upper half, buyers absorbed the selling "
                  "(a rejection wick), and the price reverts; a long at the next open can earn 1.5% before costs.")
    source = "own idea: time-of-day relative volume (Narang volume-spike family, Paleologo liquidity shocks)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        ix = df.index.tz_convert("America/New_York")
        mins = ix.hour * 60 + ix.minute
        base = df.groupby(mins)["v"].transform(lambda s: s.rolling(10, min_periods=5).mean().shift(1))
        drop = df["c"] / df["o"] - 1 < -0.008
        climax = df["v"] > 3 * base
        rejected = df["c"] > (df["h"] + df["l"]) / 2
        return (df["c"] < df["o"]) & drop & climax & rejected & (mins >= 600) & (mins <= 870)
