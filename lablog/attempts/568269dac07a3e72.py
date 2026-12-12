from lab.plugin import Strategy


class Plugin(Strategy):
    name = "fading_volume_low_bounce_1h"
    hypothesis = ("When a crypto coin sets a new 24-hour closing low on volume at least 30% below the prior 12-hour "
                  "average, the selling is running out of sellers, not building: a fresh low on fading volume is a "
                  "volume-price divergence. A green bar after it confirms the turn. A 3% stop and 5% target need "
                  "a bounce bigger than the 0.6% round-trip cost, so the edge has to be a real move, not noise. Long, 24h.")
    source = "volume-price divergence (Narang, price and volume); new idea, not in strategy-ideas.md"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.05, 24

    def entries(self, df):
        c = df["c"]
        v = df["v"]
        new_low = c <= c.rolling(24).min()
        vol_now = v.rolling(12).mean()
        fading = vol_now < 0.7 * vol_now.shift(12)
        signal_bar = new_low.shift(1, fill_value=False) & fading.shift(1, fill_value=False)
        return signal_bar & (c > df["o"])
