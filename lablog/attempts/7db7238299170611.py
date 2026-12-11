from lab.plugin import Strategy


class Plugin(Strategy):
    name = "first_hour_low_breakdown_short"
    hypothesis = ("The low of the first hour (9:30-10:30 ET) is where the morning buyers defended. If a large cap "
                  "closes below it after 1 PM on a red bar, those buyers have given up, and their stops and the "
                  "stops of longs who bought the open sit underneath. The break should run for a while, the mirror "
                  "of the opening range breakout.")
    source = "own idea: failed-support breakdown, mirror of the opening range breakout; trading folklore"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.02, 12

    def entries(self, df):
        ix = df.index.tz_convert("America/New_York")
        hhmm = ix.hour * 100 + ix.minute
        first_hour = (hhmm >= 930) & (hhmm < 1030)
        fh_low = df["l"].where(first_hour).groupby(df["session"]).transform("min")
        afternoon = (hhmm >= 1300) & (hhmm <= 1500)
        breaks = (df["c"] < fh_low) & (df["c"].shift(1) >= fh_low)
        red = df["c"] < df["o"]
        return afternoon & breaks & red
