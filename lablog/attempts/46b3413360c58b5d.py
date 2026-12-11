from lab.plugin import Strategy


class Plugin(Strategy):
    name = "opening_drive_roundtrip_short"
    hypothesis = ("When a large cap has traded more than 1% above its open and then gives back the whole move "
                  "to the open on a red bar after 10:30 ET, the early buyers are fully reversed. Stops and "
                  "stale longs sell into a fading tape, so the round trip extends lower into the afternoon.")
    source = "own idea: failed opening drive; round trip to the open (distinct from the morning-high fade)"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 16

    def entries(self, df):
        g = df.groupby("session")
        o = g["o"].transform("first")
        drive_high = g["h"].cummax()
        ix = df.index.tz_convert("America/New_York")
        in_window = (ix.hour == 10) & (ix.minute >= 30)
        return (drive_high >= o * 1.01) & (df["c"] <= o) & (df["c"] < df["o"]) & in_window
