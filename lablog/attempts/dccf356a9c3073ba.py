import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "volume_dryup_breakout_4h"
    hypothesis = ("When a coin's volume dries up for 20 four-hour bars (mean under 0.6x its 100-bar mean), sellers "
                  "and forced sellers have largely been exhausted and the price is coiling on little interest. A "
                  "green 4H close above the prior 20-bar high then shows demand returning into an empty book, and "
                  "the follow-through over 72 hours is large enough to clear the 0.6% round trip with a 6% target.")
    source = "own idea: volume compression then expansion (Wilmott volatility family), volume-led rather than range-led"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        v20 = df["v"].rolling(20).mean()
        v100 = df["v"].rolling(100).mean()
        dry = v20 < 0.6 * v100
        prior_high = df["h"].shift(1).rolling(20).max()
        return dry & (df["c"] > prior_high) & (df["c"] > df["o"])
