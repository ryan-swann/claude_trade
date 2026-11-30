from lab.plugin import Strategy


class Plugin(Strategy):
    name = "capitulation_bounce_1h"
    hypothesis = (
        "After a 24-hour fall of more than 2.5 daily standard deviations, forced sellers (liquidations, stops) "
        "have pushed price below where willing holders value it, so providing liquidity earns a bounce large "
        "enough to cover 0.30% per side. Entry waits for an hourly close above the prior high, to avoid buying mid-cascade. Rebuild of selloff_reversal_1h, which was rejected only because the "
        "evaluator found no strategy file (never gated or run on holdout); rebuilt from its brief summary with "
        "round exit values, so it is a new version rather than the identical code."
    )
    source = "runs/lab-brief.md (selloff_reversal_1h); docs/books/inside-the-black-box/mean-reversion.md"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.06, 0.06, 48

    def entries(self, df):
        c = df["c"]
        # Daily volatility from the 30 days before the 24h window, so the selloff does not inflate it.
        daily_sd = c.pct_change().rolling(720).std().shift(24) * 24 ** 0.5
        fell = c.pct_change(24) < -2.5 * daily_sd
        # Wait for an hour that closes above the prior high: the forced selling has paused.
        return fell & (c > df["h"].shift(1))
