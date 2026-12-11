from lab.plugin import Strategy


class Plugin(Strategy):
    name = "three_session_washout_long"
    hypothesis = ("A large cap down more than 8% close-to-close over the prior three sessions has been sold by "
                  "forced and risk-limit sellers. If it is above today's open at 10:00 ET that flow is spent and "
                  "liquidity providers earn a relief rally into the close, far above 0.1% round-trip cost.")
    source = "own idea: multi-day extension of second_day_capitulation_long; Paleologo liquidity"
    asset = "stock"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 24

    def entries(self, df):
        g = df.groupby("session")
        c = g["c"].last()
        drop = (c / c.shift(3) - 1).shift(1)
        ix = df.index.tz_convert("America/New_York")
        ten = (ix.hour == 10) & (ix.minute == 0)
        return (df["session"].map(drop) < -0.08) & ten & (df["c"] > g["o"].transform("first"))
