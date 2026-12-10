from lab.plugin import Strategy


class Plugin(Strategy):
    name = "weekend_gap_fill_1h"
    hypothesis = ("When crypto falls more than 1.5% between the Friday 21:00 UTC close and the Sunday 22:00 UTC bar "
                  "(the weekend gap the CME futures market leaves when it closes Friday and reopens Sunday evening), "
                  "traders who hedge or arbitrage the reopen tend to push spot back toward the Friday close; a long "
                  "bought at the Sunday 22:00 bar's next open with a 4% target (a fill plus a rebound) and a 2.5% stop "
                  "leaves a positive payoff after 0.6% round-trip costs if the fill happens more often than about half "
                  "the time. Long, 2.5%/4% bracket, 12h cap.")
    source = "CME weekend futures gap-fill (crypto market microstructure and seasonality), new angle vs weekend_drawdown_deep_1h"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.025, 0.04, 12

    def entries(self, df):
        c = df["c"]
        # 49 hourly bars back from Sunday 22:00 UTC is Friday 21:00 UTC (24/7 hourly series).
        weekend_gap = c.pct_change(49)
        sunday_reopen = (df.index.dayofweek == 6) & (df.index.hour == 22)
        return sunday_reopen & (weekend_gap < -0.015)
