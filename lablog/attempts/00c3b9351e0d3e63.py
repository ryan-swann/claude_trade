from lab.plugin import Strategy


class Plugin(Strategy):
    name = "money_flow_absorption_1h"
    hypothesis = ("When price has fallen more than 4% over 48 hours but 24-hour Chaikin money flow (close-location-weighted "
                  "volume share) is still strongly positive, buyers are absorbing the selling at lows; a green bar then "
                  "signals the absorption is winning, and the bounce can clear 0.6% round-trip costs.")
    source = "Chaikin money flow (volume and price divergence); docs/strategy-ideas.md family: volume and price divergence"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 48

    def entries(self, df):
        c, h, l, v = df["c"], df["h"], df["l"], df["v"]
        clv = ((c - l) - (h - c)) / ((h - l) + 1e-12)
        mf = (clv * v).rolling(24).sum() / (v.rolling(24).sum() + 1e-12)
        cond = (c.pct_change(48) < -0.04) & (mf > 0.15) & (c > c.shift(1))
        return cond & ~cond.shift(1, fill_value=False)
