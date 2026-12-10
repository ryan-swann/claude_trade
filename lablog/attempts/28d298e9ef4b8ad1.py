from lab.plugin import Strategy


class Plugin(Strategy):
    name = "asia_range_breakout_1h"
    hypothesis = ("The 00:00-06:59 UTC range (Asia hours, thin liquidity) is a level many traders watch; when the 08:00 UTC "
                  "London-open bar closes above it on volume over 1.5x its 24-bar mean, the break is backed by European "
                  "flow and tends to run. Long, 3% stop / 4% target, 12h cap; the wider target clears 0.6% round-trip costs.")
    source = "session range breakout / time-of-day structure (new family: range break at session open, not reversion)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.04, 12

    def entries(self, df):
        day = df.index.normalize()
        asia = df[(df.index.hour >= 0) & (df.index.hour <= 6)]
        asia_hi = asia["h"].groupby(asia.index.normalize()).max().reindex(day).values
        vol_mean = df["v"].rolling(24).mean()
        london_open = df.index.hour == 8
        return london_open & (df["c"] > asia_hi) & (df["v"] > 1.5 * vol_mean)
