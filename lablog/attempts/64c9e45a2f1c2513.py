from lab.plugin import Strategy


class Plugin(Strategy):
    name = "quiet_morning_expansion_long"
    hypothesis = ("A large cap whose first two hours (9:30-11:30 ET) stayed in a tight range (under 0.6% of the open) "
                  "has no news in hand. When it breaks above that morning high on a green 15Min bar with volume 1.5x "
                  "the morning average after 1 PM, the afternoon volume is new information, and the breakout carries.")
    source = "own idea: morning volatility compression then afternoon expansion (stock, intraday)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 16

    def entries(self, df):
        ix = df.index.tz_convert("America/New_York")
        minutes = ix.hour * 60 + ix.minute
        morning = (minutes >= 570) & (minutes < 690)       # 9:30 to 11:30 ET
        after = (minutes >= 780) & (minutes < 930)         # 1:00 to 3:30 PM ET
        mdf = df[morning]
        hi = df["session"].map(mdf.groupby("session")["h"].max())
        lo = df["session"].map(mdf.groupby("session")["l"].min())
        op = df["session"].map(mdf.groupby("session")["o"].first())
        vol = df["session"].map(mdf.groupby("session")["v"].mean())
        quiet = (hi - lo) < 0.006 * op
        brk = (df["c"] > hi) & (df["c"] > df["o"]) & (df["v"] > 1.5 * vol) & quiet & after
        first = brk & (brk.astype(int).groupby(df["session"]).cumsum() == 1)
        return first
