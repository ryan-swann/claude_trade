from lab.plugin import Strategy


class Plugin(Strategy):
    name = "bb_squeeze_breakout_15m"
    hypothesis = ("Intraday volatility compression resolves into a directional move: when 20-bar Bollinger bandwidth "
                  "sits in its lowest 20% of the past 60 bars and a 15Min bar then closes above the upper band, "
                  "the breakout carries because compressed stocks attract stop-entry buying; 0.10% round-trip cost "
                  "is small against a 1.5% target.")
    source = "Wilmott, volatility; docs/strategy-ideas.md C5 (stock version)"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 16

    def entries(self, df):
        c = df["c"]
        mid = c.rolling(20).mean()
        sd = c.rolling(20).std()
        upper = mid + 2 * sd
        bw = (upper - (mid - 2 * sd)) / mid
        squeeze = bw <= bw.rolling(60).quantile(0.2)
        breakout = (c > upper) & (c.shift(1) <= upper.shift(1))
        return breakout & squeeze.shift(1, fill_value=False)
