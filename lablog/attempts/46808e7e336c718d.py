from lab.plugin import Strategy


class Plugin(Strategy):
    name = "weekend_drawdown_monday_1h"
    hypothesis = ("A weekend drawdown in crypto happens on thin Saturday and Sunday liquidity and overshoots; when the "
                  "weekend falls more than 3%, the first hour of Monday's European open (08:00 UTC) tends to see "
                  "the flow that reverts it. Long from 08:00 UTC on Mondays, 3%/5% bracket, 24h hold.")
    source = "weekend liquidity and day-of-week seasonality (new angle; not the 24h selloff family)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.05, 24

    def entries(self, df):
        c = df["c"]
        weekend_ret = c.pct_change(48)
        monday_open = (df.index.dayofweek == 0) & (df.index.hour == 8)
        return monday_open & (weekend_ret < -0.03)
