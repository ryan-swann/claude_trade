from lab.plugin import Strategy


class Plugin(Strategy):
    name = "asia_drop_london_reversion_1h"
    hypothesis = ("A drop of more than 2% from the 00:00 UTC open to the 07:00 UTC close happens on thin Asia-session "
                  "books; when European volume arrives at the 08:00 UTC London open the selling is absorbed and price "
                  "reverts. A 2% fall leaves a reversion large enough to clear 0.6% round-trip costs. Long at 08:00 UTC, "
                  "3% stop / 4% target, 12h cap.")
    source = "session liquidity and intraday seasonality (new angle: Asia drop, London reversion; not the Asia drift or London breakout)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.04, 12

    def entries(self, df):
        day_open = df["o"].groupby(df.index.normalize()).transform("first")
        asia_ret = df["c"] / day_open - 1
        last_asia_bar = df.index.hour == 7
        return last_asia_bar & (asia_ret < -0.02)
