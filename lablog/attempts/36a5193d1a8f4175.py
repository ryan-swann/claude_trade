from lab.plugin import Strategy


class Plugin(Strategy):
    name = "deep_gap_down_short"
    hypothesis = ("A gap down over 6 percent marks a major repricing that holders cannot exit in one morning, so selling "
                  "continues into the close. earnings_gap_drift_short beat random timing (p 0.01) at 4 percent but the "
                  "move was too small; larger surprises should drift more.")
    source = "post-earnings-announcement drift: drift grows with surprise size; follow-up to earnings_gap_drift_short"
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
        return second & (gap < -0.06) & (df["c"] < opn)
