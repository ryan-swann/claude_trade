from lab.plugin import Strategy


class Plugin(Strategy):
    name = "earnings_gap_drift_short"
    hypothesis = ("A gap down over 4 percent is almost always bad news. Institutions sell over the whole day, so if price "
                  "is still below the open after 30 minutes it keeps drifting down into the close; the move is large "
                  "against 0.10 percent round-trip costs.")
    source = "post-earnings-announcement drift literature (not in the backlog: news-sized gaps, short continuation)"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    symbols = ("NVDA", "TSLA", "AMD", "META", "NFLX", "AMZN", "GOOGL", "AVGO", "CRM", "ADBE", "ORCL", "NOW", "INTU",
               "QCOM", "UBER", "PANW", "MU", "LRCX", "AMAT", "KLAC", "ANET", "CRWD", "PYPL", "NKE", "INTC", "SNPS",
               "CDNS", "BKNG", "LLY", "UNH", "GE", "CAT", "DIS", "TXN", "ADI", "ISRG", "REGN", "ELV", "SBUX", "GS")
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.08, 26

    def entries(self, df):
        day = df.groupby("session").agg(o=("o", "first"), c=("c", "last"))
        gap = df["session"].map(day["o"] / day["c"].shift(1) - 1)
        opn = df["session"].map(day["o"])
        second = df.groupby("session").cumcount() == 1
        return second & (gap < -0.04) & (df["c"] < opn)
