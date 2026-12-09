from lab.plugin import Strategy


class Plugin(Strategy):
    name = "quiet_low_volume_low_1h"
    hypothesis = ("Volume-price divergence on the way down: when crypto makes a new 48-hour closing low while the "
                  "last 6 hours trade at under half the 48-hour average volume, the selling is exhausted rather than "
                  "forced, and the next move up is a snap-back from a thin tape. Distinct from the falling-volume "
                  "selloff rebounds already tested because it keys on volume dry-up at the low, not the size of the fall. "
                  "Long, 3%/5% bracket, 24h hold, so a real snap-back clears 0.6% round-trip costs.")
    source = "Wyckoff volume-price divergence (no-supply test); backlog C1 angle of a fall on falling volume"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.05, 24

    def entries(self, df):
        c, v = df["c"], df["v"]
        new_low = c <= c.rolling(48).min()
        vol_dry = v.rolling(6).mean() < 0.5 * v.rolling(48).mean()
        return new_low & vol_dry
