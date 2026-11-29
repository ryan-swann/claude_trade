from lab.plugin import Strategy


class Plugin(Strategy):
    name = "weekly_high_trend_4h"
    hypothesis = ("Crypto information and attention diffuse over days, so a close above the prior 7-day high within "
                  "a 30-day uptrend tends to continue. Multi-day holds and a wide target make 0.60% round-trip costs "
                  "small, unlike intraday breakouts.")
    source = "docs/books/inside-the-black-box/trend-following.md"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.06, 0.15, 18

    def entries(self, df):
        c = df["c"]
        week_high = df["h"].shift(1).rolling(42).max()
        return (c > week_high) & (c > c.rolling(180).mean())
