from lab.plugin import Strategy


class Plugin(Strategy):
    name = "quiet_pullback_uptrend_4h"
    hypothesis = ("In an established uptrend, a 3-bar pullback of more than 4% on below-average volume is a lack of "
                  "sellers rather than distribution: volume divergence on the way down means the sell-off is not "
                  "supported, so the trend resumes; a green bar closes the entry trigger.")
    source = "volume/price divergence (Narang, volume-price); docs/strategy-ideas.md C2 family"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.08, 18

    def entries(self, df):
        c, v = df["c"], df["v"]
        uptrend = c > c.rolling(200).mean()
        dip = c.pct_change(3) < -0.04
        quiet = v.rolling(3).mean() < 0.7 * v.rolling(100).mean().shift(3)
        green = c > df["o"]
        cond = uptrend & dip & quiet & green
        return cond & ~cond.shift(1, fill_value=False)
