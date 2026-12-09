from lab.plugin import Strategy


class Plugin(Strategy):
    name = "wide_range_trend_bar_4h"
    hypothesis = ('On 4-hour bars, a range more than 2x its 20-bar average that closes in the top quarter of the bar, while the close is above its 100-bar mean, shows aggressive buying that persists: a 3%/6% bracket should beat random entries after 0.6% round-trip costs.')
    source = "original: range-expansion trend bar (volatility family not yet tested; see docs/strategy-ideas.md C9 for the related volume version)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        rng = df["h"] - df["l"]
        clv = (df["c"] - df["l"]) / rng.where(rng > 0)
        wide = rng > 2 * rng.rolling(20).mean()
        up_close = clv > 0.75
        trend = df["c"] > df["c"].rolling(100).mean()
        cond = wide & up_close & trend
        return cond & ~cond.shift(1, fill_value=False)
