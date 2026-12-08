from lab.plugin import Strategy


class Plugin(Strategy):
    name = "upside_shock_momentum_1h"
    hypothesis = ("A 24-hour rise of more than 2.5 daily standard deviations, in a coin already above its 90-day mean, "
                  "draws attention-driven retail buying and short covering that lasts days. A 12 percent target over "
                  "72 hours leaves room to pay 0.60 percent round-trip costs.")
    source = "crypto time-series momentum and investor attention literature (Liu and Tsyvinski)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.12, 72

    def entries(self, df):
        c = df["c"]
        sd = c.pct_change().rolling(720).std() * 24 ** 0.5
        cond = (c.pct_change(24) > 2.5 * sd) & (c > c.rolling(2160).mean())
        return cond & ~cond.shift(1, fill_value=False)
