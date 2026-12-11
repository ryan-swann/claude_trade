from lab.plugin import Strategy


class Plugin(Strategy):
    name = "range_expansion_hold_15m"
    hypothesis = ("Stock long: once a session's high-low range so far is at least 75% of the prior session's full range "
                  "and the stock is still holding above its open after 10:30 ET, the early expansion reflects "
                  "information-driven demand that keeps carrying price higher; quiet sessions do not show this.")
    source = "Narang, volatility regimes; ORB family, but a range-expansion filter instead of a breakout level"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 16

    def entries(self, df):
        day = df["session"]
        bar_no = df.groupby(day).cumcount()
        sess_hi = df["h"].groupby(day).cummax()
        sess_lo = df["l"].groupby(day).cummin()
        sess_open = df["o"].groupby(day).transform("first")
        daily = df.groupby(day).agg(h=("h", "max"), l=("l", "min"))
        prior_range = (daily["h"] - daily["l"]).shift(1)
        prior = day.map(prior_range)
        green = df["c"] > df["o"]
        holding = df["c"] > sess_open
        expanded = (sess_hi - sess_lo) >= 0.75 * prior
        return (bar_no >= 4) & expanded & holding & green & (prior > 0)
