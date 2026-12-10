from lab.plugin import Strategy


class Plugin(Strategy):
    name = "crypto_low_sweep_reclaim_4h"
    hypothesis = ('A 4Hour bar that pierces the lowest low of the prior 42 bars (about a week) and then closes back above that '
                  'old low on a green bar has swept resting stop orders and shown that sellers are exhausted; the stops are '
                  'pulled in and the reclaim is a liquidity event that tends to be followed by a rebound, so a long at the next '
                  'open with a 3% stop and 6% target can clear the 0.6% round-trip cost.')
    source = "liquidity sweep / stop-run reversal (trading folklore); range reversion family; docs/strategy-ideas.md C7 angle on 4Hour bars"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        prior_low = df["l"].shift(1).rolling(42).min()
        swept = df["l"] < prior_low
        reclaimed = (df["c"] > prior_low) & (df["c"] > df["o"])
        return swept & reclaimed
