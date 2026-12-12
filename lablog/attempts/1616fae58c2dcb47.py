from lab.plugin import Strategy


class Plugin(Strategy):
    name = "us_close_volume_flush_1h"
    hypothesis = ("At the US cash-equity close (20:00 UTC bar), a red hour on more than 2x its 24-bar average volume is "
                  "a forced-seller flush: institutional rebalancing and ETF flows sell into a close with no follow-on bids, "
                  "and thin overnight books revert it, so the next hour's open is a buy after a flush.")
    source = "seasonality / intraday flow literature (Narang, time-of-day); docs/strategy-ideas.md C3 family"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.03, 8

    def entries(self, df):
        red = df["c"] < df["o"]
        heavy = df["v"] > 2 * df["v"].rolling(24).mean().shift(1)
        at_close = df.index.hour == 20
        return at_close & red & heavy
