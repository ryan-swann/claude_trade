import numpy as np

from lab.plugin import Strategy


class Plugin(Strategy):
    name = "confirmed_selloff_turn_1h"
    hypothesis = (
        "After a 24h fall beyond 2.5 daily standard deviations, forced sellers (liquidations, stops) push price "
        "below where willing holders value it, and liquidity providers are paid for the rebound. Buying blindly "
        "(selloff_rebound_1h, +0.00%) enters while the cascade still runs; waiting for an hourly close above the "
        "prior hour's high shows the forced flow has paused. selloff_reversal_1h was rejected only because its "
        "file was missing at submit time; this is a freshly written, simple version of the idea under a new name."
    )
    source = "runs/lab-brief.md history; docs/books/inside-the-black-box/mean-reversion.md"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 48

    def entries(self, df):
        c = df["c"]
        daily_sd = np.log(c).diff().rolling(720).std() * np.sqrt(24)
        # volatility measured before the fall, so the fall does not inflate its own threshold
        fell = np.log(c / c.shift(24)) < -2.5 * daily_sd.shift(24)
        turned = c > df["h"].shift(1)
        return fell & turned
