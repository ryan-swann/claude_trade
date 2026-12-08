from lab.plugin import Strategy


class Plugin(Strategy):
    name = "us_europe_handoff_1h"
    hypothesis = ("Crypto spot flow is thin in the 08:00-16:00 UTC (European) session; when that session falls more "
                  "than 2% the 16:00 UTC handoff to US liquidity tends to absorb the selling, so a long at 16:00 UTC "
                  "with a 3/2 bracket and an 8-hour limit can clear 0.6% costs.")
    source = "seasonality / session-flow literature (Baur and Dimpfl, intraday crypto patterns); docs/strategy-ideas.md C3 family"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.03, 8

    def entries(self, df):
        c = df["c"]
        session_ret = c / c.shift(7) - 1
        at_handoff = df.index.hour == 15
        return at_handoff & (session_ret < -0.02)
