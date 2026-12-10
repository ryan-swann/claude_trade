from lab.plugin import Strategy


class Plugin(Strategy):
    name = "month_trend_thrust_4h"
    hypothesis = ("A coin that first moves up more than 30% over 30 days has attracted attention flows that "
                  "arrive slowly (retail, media, listings), so the trend persists for days; wide exits let a "
                  "winner run far past the 0.6% round trip.")
    source = "time-series momentum (Narang, trend following); 30-day horizon, unlike the 5-day weekend carry"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.06, 0.12, 18

    def entries(self, df):
        hot = df["c"] / df["c"].shift(180) - 1 > 0.30
        return hot & ~hot.shift(1, fill_value=False)
