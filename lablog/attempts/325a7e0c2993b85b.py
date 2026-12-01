from lab.plugin import Strategy


class Plugin(Strategy):
    name = "forced_selling_rebound_1h"
    hypothesis = (
        "After a 24-hour fall of more than 2.5 daily standard deviations, forced sellers (liquidations, "
        "stops) have pushed price below where willing holders would trade, so buyers who supply liquidity "
        "are paid by a rebound large enough to cover 0.30% per side. Reimplementation of selloff_reversal_1h, "
        "which was rejected only because its file was missing at evaluation, never on a gate or the holdout."
    )
    source = "lab brief history (selloff_reversal_1h); docs/books/inside-the-black-box/mean-reversion.md"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.06, 0.10, 72

    def entries(self, df):
        c = df["c"]
        day_move = c / c.shift(24) - 1
        # Daily volatility from the 30 days before the fall, so the fall does not inflate its own yardstick.
        daily_sd = c.pct_change().rolling(720).std().shift(24) * 24 ** 0.5
        # Only after an up-trend: leveraged longs are crowded then, so the fall is more likely forced.
        was_up = c.shift(24) > c.shift(24).rolling(720).mean()
        deep = (day_move < -2.5 * daily_sd) & was_up
        return deep & ~deep.shift(1, fill_value=False)
