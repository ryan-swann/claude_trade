from lab.plugin import Strategy


class Plugin(Strategy):
    name = "ema_cross_regime_4h"
    hypothesis = ("A 4-hour EMA(12) crossing above EMA(48) (about 2 days over 8 days) marks a regime change in "
                  "crypto; trends are persistent for days because flows and leverage follow price, so a 5/10 "
                  "bracket over 72 hours can clear 0.6% round-trip costs.")
    source = "Moskowitz, Ooi, Pedersen (time-series momentum); moving-average regime filter, docs/strategy-ideas.md family list"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.10, 18

    def entries(self, df):
        c = df["c"]
        fast = c.ewm(span=12, adjust=False).mean()
        slow = c.ewm(span=48, adjust=False).mean()
        above = fast > slow
        return above & ~above.shift(1, fill_value=False)
