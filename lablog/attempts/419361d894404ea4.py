from lab.plugin import Strategy


class Plugin(Strategy):
    name = "weekend_momentum_carry_1h"
    hypothesis = ('A crypto coin that is up more than 3% over the last five days tends to keep rising through the thin Friday-to-Monday weekend, '
                  'because weekly momentum persists while weekend liquidity is low and slow to reprice, so a Friday 20:00 UTC long can clear 0.6% round-trip costs.')
    source = "time-series momentum (Narang trend family); weekend seasonality; docs/strategy-ideas.md C4 angle"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.04, 0.06, 52

    def entries(self, df):
        c = df["c"]
        week_up = c.pct_change(120) > 0.03
        friday_eve = (df.index.dayofweek == 4) & (df.index.hour == 20)
        return friday_eve & week_up
