from lab.plugin import Strategy


class Plugin(Strategy):
    name = "earnings_gap_drift_long"
    hypothesis = ("A gap up over 4 percent is almost always real news (earnings, guidance). Funds can't fill in minutes, "
                  "so if price holds above the open after 30 minutes it drifts into the close. A news-sized gap and a hold "
                  "to the close should move well beyond costs, unlike gap_and_go's 2 percent gap and 3 percent target.")
    source = "post-earnings-announcement drift literature; follow-up to gap_and_go (random p 0.03)"
    asset = "stock"
    side = "long"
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
        return second & (gap > 0.04) & (df["c"] > opn)
