from lab.plugin import Strategy


class Plugin(Strategy):
    name = "us_open_momentum_1h"
    hypothesis = ('Around the US equity cash open (13:00-14:00 UTC) spot and ETF flows arrive in crypto all at once; '
                  'when the prior 4 hours were up, the 13:00 UTC hour bar confirms the flow and price keeps rising, '
                  'so we buy the next open and hold 8 hours with a 3% stop and 6% target.')
    source = "seasonality literature (time-of-day flow); docs/strategy-ideas.md C3 family, new hour"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 8

    def entries(self, df):
        c = df["c"]
        at_open = df.index.hour == 13
        return at_open & (c.pct_change(4) > 0)
