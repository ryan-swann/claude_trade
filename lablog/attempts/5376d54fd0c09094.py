from lab.plugin import Strategy


class Plugin(Strategy):
    name = "selloff_reversal_trial_1h"
    hypothesis = ("After a 24-hour fall of more than 2.5 daily standard deviations, forced sellers (liquidations, stops) "
                  "have pushed price below fair value; buying the first up hour is paid for providing liquidity. "
                  "The expected rebound is several percent, large against 0.60% round-trip costs.")
    source = ("docs/books/inside-the-black-box/mean-reversion.md; re-seeded by hand from lablog/attempts/258fd667cd6d4f35.py, "
              "the only idea that passed the research gate (2026-11-29) before a guard bug deleted it")
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.06, 0.06, 48

    def entries(self, df):
        c = df["c"]
        daily_vol = c.pct_change().rolling(720).std() * 24 ** 0.5
        shock = c.pct_change(24) < -2.5 * daily_vol
        return shock & (c > df["o"])
