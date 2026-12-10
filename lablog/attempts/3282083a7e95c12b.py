from lab.plugin import Strategy
import numpy as np


class Plugin(Strategy):
    name = "obv_bullish_divergence_4h"
    hypothesis = ("When 4H price makes a new 30-bar closing low but cumulative signed volume (on-balance volume) "
                  "is higher than it was 30 bars earlier, sellers are hitting bids that accumulators are taking, "
                  "so the low tends to hold; a 6% target needs a real rebound to clear the 0.6% round-trip cost.")
    source = "docs/books/inside-the-black-box (volume and price divergence, on-balance volume); Narang, volume-price alphas"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        direction = np.sign(df["c"].diff().fillna(0.0))
        obv = (direction * df["v"]).cumsum()
        new_low = df["c"] <= df["c"].rolling(30).min()
        obv_higher = obv > obv.shift(30)
        green = df["c"] > df["o"]
        return new_low & obv_higher & green
