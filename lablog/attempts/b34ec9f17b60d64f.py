from lab.plugin import Strategy


class Plugin(Strategy):
    name = "weekend_drawdown_deep_1h"
    hypothesis = ("A deep weekend drawdown (more than 5% over the 48 hours before Monday) in crypto comes from thin "
                  "Saturday and Sunday liquidity; the Monday 08:00 UTC European open brings the flow that reverts "
                  "it, and a 5% fall leaves a large enough reversion to pay 0.6% round-trip costs. Long, 3%/5% bracket, 24h.")
    source = "weekend liquidity and day-of-week seasonality (v2 of weekend_drawdown_monday_1h, deeper threshold)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.05, 24

    def entries(self, df):
        c = df["c"]
        weekend_ret = c.pct_change(48)
        monday_open = (df.index.dayofweek == 0) & (df.index.hour == 8)
        return monday_open & (weekend_ret < -0.05)
