from lab.plugin import Strategy


class Plugin(Strategy):
    name = "london_open_asia_range_breakout_1h"
    hypothesis = ("The Asian session (00:00-07:00 UTC) sets a overnight range in crypto when liquidity is thin. A tight "
                  "range (under 4% of price) means orders have built up on both sides; a 07:00 UTC bar that closes above "
                  "the Asian high is London-open flow taking the range, which tends to keep going for hours. Long, next "
                  "open, 2%/4% bracket, 12h cap; the 4% target clears the 0.6% round-trip cost by a wide margin.")
    source = "session range breakout at the London open (time-of-day seasonality; FX session-range practice)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 12

    def entries(self, df):
        day = df.index.normalize()
        asia = df.index.hour < 7
        hi = df["h"].where(asia).groupby(day).transform("max")
        lo = df["l"].where(asia).groupby(day).transform("min")
        tight = (hi - lo) / df["c"] < 0.04
        return (df.index.hour == 7) & tight & (df["c"] > hi)
