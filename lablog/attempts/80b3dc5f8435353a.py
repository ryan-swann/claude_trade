import pandas as pd

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "nr7_day_breakout"
    hypothesis = (
        "After a session whose high-low range is the narrowest of the last 7 sessions, volatility is compressed; "
        "the first 15Min close above the prior session high before 11:00 ET on such a day marks a range-expansion "
        "day that tends to carry into the afternoon, so it should beat random entries after 0.10% stock round-trip costs."
    )
    source = "Crabel (1990), Day Trading with Short Term Price Patterns: NR7 and opening range expansion (not in docs/books)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    symbols = None
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 26

    def entries(self, df):
        day = df.groupby("session").agg(hi=("h", "max"), lo=("l", "min"))
        rng = day["hi"] - day["lo"]
        prev_rng = rng.shift(1)
        nr7 = prev_rng <= prev_rng.rolling(7).min()
        s = df["session"]
        narrow = s.map(nr7).fillna(False).astype(bool)
        prior_high = s.map(day["hi"].shift(1))
        cross = (df["c"] > prior_high) & (df["c"].shift(1) <= prior_high)
        et = df.index.tz_convert("America/New_York")
        mins = pd.Series(et.hour * 60 + et.minute, index=df.index)
        window = (mins >= 9 * 60 + 45) & (mins < 11 * 60)
        sig = narrow & cross & window
        return sig.astype(int).groupby(s).cumsum() == 1
