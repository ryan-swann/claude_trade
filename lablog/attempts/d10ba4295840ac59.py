from lab.plugin import Strategy


class Plugin(Strategy):
    name = "volume_climax_flush_1h"
    hypothesis = ("A single hour that falls more than 3 hourly standard deviations on more than 3x normal "
                  "volume is a liquidation cascade: price-insensitive selling that exhausts liquidity. Buyers "
                  "who step in are paid a rebound large enough to cover 0.30% per side. Unlike the earlier "
                  "24h-selloff versions, this requires direct evidence of forced flow (volume climax).")
    source = "docs/books/inside-the-black-box/mean-reversion.md (liquidity imbalances)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.06, 48

    def entries(self, df):
        ret = df["c"].pct_change()
        sd = ret.rolling(720).std().shift(1)
        vol = df["v"].rolling(168).mean().shift(1)
        return (ret < -3 * sd) & (df["v"] > 3 * vol)
