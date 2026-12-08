from lab.plugin import Strategy


class Plugin(Strategy):
    name = "weekly_loser_turn_long"
    hypothesis = ("A large cap down more than 8 percent over the prior five sessions has been pushed by forced or "
                  "risk-limit selling. If it is above its open after 30 minutes, that pressure has paused and value "
                  "buyers lift it into the close, by far more than 0.10 percent round-trip costs.")
    source = "short-term reversal literature (weekly losers rebound), applied to one intraday session"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    symbols = ("NVDA", "TSLA", "AMD", "META", "NFLX", "AMZN", "GOOGL", "AVGO", "CRM", "ADBE", "ORCL", "NOW", "INTU",
               "QCOM", "UBER", "PANW", "MU", "LRCX", "AMAT", "KLAC", "ANET", "CRWD", "PYPL", "NKE", "INTC", "SNPS",
               "CDNS", "BKNG", "LLY", "UNH", "GE", "CAT", "DIS", "TXN", "ADI", "ISRG", "REGN", "ELV", "SBUX", "GS")
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 26

    def entries(self, df):
        day = df.groupby("session").agg(o=("o", "first"), c=("c", "last"))
        week = df["session"].map((day["c"] / day["c"].shift(5) - 1).shift(1))
        opn = df["session"].map(day["o"])
        second = df.groupby("session").cumcount() == 1
        return second & (week < -0.08) & (df["c"] > opn)
