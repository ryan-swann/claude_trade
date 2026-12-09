from lab.plugin import Strategy


class Plugin(Strategy):
    name = "funding_clock_dip_1h"
    hypothesis = ('Perpetual-futures funding is charged at 00, 08 and 16 UTC, and traders who want to avoid paying it '
                  'sell in the hour before each charge. A 3-hour drop of more than 1% into the 07:00, 15:00 or 23:00 UTC '
                  'entry is that forced selling; it tends to revert once funding is paid. Enter at the next hour, 1 hour '
                  'before the settlement, and hold through it for up to 8 hours.')
    source = "perpetual funding mechanics; docs/strategy-ideas.md (seasonality family, new clock angle)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.03, 8

    def entries(self, df):
        c = df["c"]
        pre_settle = (df.index.hour % 8) == 6
        dip = c.pct_change(3) < -0.01
        return pre_settle & dip
