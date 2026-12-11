from lab.plugin import Strategy


class Plugin(Strategy):
    name = "friday_afternoon_weakness_short"
    hypothesis = ("On Fridays, funds cut gross exposure before the weekend and retail sells ahead of it. A large cap "
                  "that is already more than 0.5% below its open at 1:30 PM ET is being sold by people who must "
                  "reduce risk, so the selling tends to continue into the close. Short at the next bar, 1% stop, 1% target.")
    source = "own idea: day-of-week weekend de-risking flow (not in backlog; Friday seasonality)"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.01, 8

    def entries(self, df):
        o = df.groupby("session")["o"].transform("first")
        ix = df.index.tz_convert("America/New_York")
        friday_130 = (ix.dayofweek == 4) & (ix.hour == 13) & (ix.minute == 30)
        return friday_130 & (df["c"] < o * 0.995)
