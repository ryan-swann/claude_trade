from lab.plugin import Strategy


class Plugin(Strategy):
    name = "friday_expiry_drift_1h"
    hypothesis = ("Crypto's weekly options expire Friday 08:00 UTC, and the hedging that pinned price into expiry is "
                  "released afterwards; the first hour after expiry (09:00 UTC bar) tends to drift up as dealers "
                  "rebalance back to flat. Long at the 09:00 UTC Friday bar, 3%/5% bracket, 12h hold; a 5% target "
                  "is needed to clear 0.6% round-trip costs.")
    source = "options expiry and pinning (weekly Friday 08:00 UTC expiry); day-of-week seasonality family"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.05, 12

    def entries(self, df):
        return (df.index.dayofweek == 4) & (df.index.hour == 9)
