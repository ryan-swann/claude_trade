from lab.plugin import Strategy


class Plugin(Strategy):
    name = "hourly_low_sweep_reversal"
    hypothesis = ("Stop orders rest just below the last hour's low in liquid stocks. When a 5Min bar pushes through that "
                  "low and then closes back above it on a green bar, the stops have been taken and limit buyers absorbed "
                  "them, so price tends to lift for the next hour. The 1.2% target is large against 0.10% round-trip stock costs.")
    source = ("trading folklore (stop runs / liquidity sweeps); Paleologo, microstructure; Narang, mean reversion; "
              "distinct from prior_day_low_reclaim (prior day's low) and orb_fail_reversal (failed breakout up)")
    asset = "stock"
    side = "long"
    timeframe = "5Min"
    stop_pct, tp_pct, max_hold_bars = 0.008, 0.012, 12

    def entries(self, df):
        ny = df.index.tz_convert("America/New_York")
        hour = ny.hour + ny.minute / 60
        prior_low = df.groupby("session")["l"].transform(lambda s: s.shift(1).rolling(12).min())
        swept = df["l"] < prior_low
        reclaimed = df["c"] > prior_low
        green = df["c"] > df["o"]
        window = (hour >= 10) & (hour < 15)
        return swept & reclaimed & green & window
