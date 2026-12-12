import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "rsi_bullish_divergence_4h"
    hypothesis = ("When price sets a new 30-bar closing low but Wilder RSI(14) is already 5+ points above its own "
                  "30-bar minimum, selling momentum is fading while price is still falling; the next green 4H bar "
                  "confirms dip buyers. Unlike the OBV divergence test, RSI is price-normalised momentum, so it "
                  "isolates exhaustion rather than volume flow. A 3% stop and 6% target clear the 1.5% round trip "
                  "fee floor with room to spare.")
    source = "Wilder RSI; classic bullish divergence; own idea (new oscillator angle, cf. obv_bullish_divergence_4h)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        c = df["c"]
        delta = c.diff()
        up = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
        dn = (-delta).clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
        rsi = 100 - 100 / (1 + up / dn)
        new_low = c < c.shift(1).rolling(30).min()
        rsi_off_low = rsi > rsi.shift(1).rolling(30).min() + 5
        # signal: the prior bar set the new low with RSI off its floor; this bar is green
        setup = (new_low & rsi_off_low).shift(1, fill_value=False)
        return setup & (c > df["o"])
