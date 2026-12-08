from lab.plugin import Strategy


class Plugin(Strategy):
    name = "flat_open_drive_long"
    hypothesis = ("On a no-gap open (today's open within 0.5% of yesterday's close), a stock that is up more than 1% "
                  "from its open by 10:00 ET has shown real buying without a news gap, so late chasers and index flows "
                  "push it further for the next hours; this differs from gap fades, which need a 2%+ gap.")
    source = "trading folklore (opening drive); intraday momentum literature (Gao et al. 2018)"
    asset = "stock"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 24

    def entries(self, df):
        ny_hour = df.index.tz_convert("America/New_York").hour
        ny_minute = df.index.tz_convert("America/New_York").minute
        day_open = df.groupby("session")["o"].transform("first")
        daily_close = df.groupby("session")["c"].last()
        prev_close = df["session"].map(daily_close.shift(1))
        no_gap = (day_open / prev_close - 1).abs() < 0.005
        drive = df["c"] / day_open - 1 > 0.01
        at_ten = (ny_hour == 10) & (ny_minute == 0)
        return (at_ten & no_gap & drive).fillna(False).astype(bool)
