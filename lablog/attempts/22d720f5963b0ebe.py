from lab.plugin import Strategy


class Plugin(Strategy):
    name = "upside_climax_short_15m"
    hypothesis = ("A stock that has run up 1.5% or more from its open and then prints a new session high on a 15Min bar "
                  "with over 3x its recent volume but closes in the bottom 30% of that bar is a blow-off: late buyers "
                  "absorb the supply and the rejection traps them, so the stock gives back the move over the next two "
                  "hours. Short, 1% stop, 1.5% target, 8-bar (2h) time stop, entered after 10:30 ET.")
    source = "volume climax and exhaustion reversal, short side (mirror-image of the volume_climax idea; no existing stock short climax)"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        et = df.index.tz_convert("America/New_York")
        minutes = et.hour * 60 + et.minute
        session_open = df["o"].groupby(df["session"]).transform("first")
        session_high = df["h"].groupby(df["session"]).cummax()
        up_from_open = session_high / session_open - 1
        avg_vol = df["v"].rolling(20).mean().shift(1)
        rng = (df["h"] - df["l"]).replace(0, float("nan"))
        close_pos = (df["c"] - df["l"]) / rng
        new_high = df["h"] >= session_high
        climax = df["v"] > 3 * avg_vol
        return (
            (minutes >= 10 * 60 + 30) & (up_from_open >= 0.015) & new_high & climax & (close_pos <= 0.3)
        ).fillna(False)
