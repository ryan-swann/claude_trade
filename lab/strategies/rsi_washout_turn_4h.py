from lab.plugin import Strategy


class Plugin(Strategy):
    name = "rsi_washout_turn_4h"
    hypothesis = ("RSI(14) on 4H bars below 20 happens only in waterfall selloffs; the first green bar after is a short-covering "
                  "and dip-buying turn. The 3-day-plus overshoot is large enough that a 6% target clears 0.6% round trip costs. "
                  "Selloff rebounds have worked in the trial lane; this uses a momentum-oscillator extreme rather than a return threshold.")
    source = "own idea: Wilder RSI extreme as capitulation detector"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.06, 18

    def entries(self, df):
        d = df["c"].diff()
        up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
        dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
        rsi = 100 - 100 / (1 + up / dn)
        return (rsi.shift(1) < 20) & (df["c"] > df["o"])
