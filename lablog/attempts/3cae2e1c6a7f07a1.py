from lab.plugin import Strategy


class Plugin(Strategy):
    name = "climax_bar_rejection_short"
    hypothesis = ("In a large cap already up more than 1.5% from the session open, a 15Min bar whose range is at "
                  "least 3x its 20-bar average and that closes in the bottom 30% of its range is a blow-off "
                  "rejection: buyers pushed hard and sellers absorbed it. Short the next open and the stock "
                  "tends to keep giving back the spike before the close.")
    source = "own idea: intraday climax / exhaustion-bar reversal (Wyckoff-style upthrust); short-side mirror of the climax washout"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        rng = df["h"] - df["l"]
        avg_rng = rng.shift(1).rolling(20).mean()
        up_day = df["c"] / o - 1 > 0.015
        climax = rng >= 3 * avg_rng
        rejected = (df["c"] - df["l"]) <= 0.3 * rng
        ix = df.index.tz_convert("America/New_York")
        midday = (ix.hour >= 10) & (ix.hour <= 14)
        return up_day & climax & rejected & midday
