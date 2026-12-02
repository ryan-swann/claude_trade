from lab.plugin import Strategy


class Plugin(Strategy):
    name = "selloff_rebound_1h"
    hypothesis = (
        "After a 24-hour fall of more than 2.5 daily standard deviations, forced sellers (liquidations, "
        "stops) have pushed price below fair value; liquidity providers are paid to buy it back, so price "
        "rebounds more than random entries after costs. Re-submission of the earlier selloff_reversal_1h "
        "idea, which was rejected only because its file was missing, not on results."
    )
    source = "docs/books/elements-of-quantitative-investing/fundamental-factor-models.md (short-term reversal)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 48

    def entries(self, df):
        c = df["c"]
        ret24 = c / c.shift(24) - 1
        daily_sd = c.pct_change().rolling(720).std() * (24 ** 0.5)
        sig = ret24 < -2.5 * daily_sd
        return sig & ~sig.shift(1, fill_value=False)
