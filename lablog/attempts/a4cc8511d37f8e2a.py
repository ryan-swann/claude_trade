from lab.plugin import Strategy


class Plugin(Strategy):
    name = "distribution_day_fade_short"
    hypothesis = ("A session whose range is more than twice its 20-session average and that closes in the bottom "
                  "25% of its range is a distribution day: sellers were in control into the close. Shorting the "
                  "next morning when the stock is still below the open at 10:00 ET rides the overnight follow-through "
                  "as trapped longs cut, which costs less than the 0.05% stock fee for a 1.5% move.")
    source = "trading folklore (distribution days); own idea using the session-level range expansion"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        g = df.groupby("session")
        day_o = g["o"].first()
        day_c = g["c"].last()
        day_h = g["h"].max()
        day_l = g["l"].min()
        rng = day_h - day_l
        loc = (day_c - day_l) / rng.where(rng > 0)
        wide = rng > 2 * rng.rolling(20).mean().shift(1)
        distrib = (wide & (loc < 0.25) & (day_c < day_o)).shift(1, fill_value=False)
        ix = df.index.tz_convert("America/New_York")
        ten = (ix.hour == 10) & (ix.minute == 0)
        below_open = df["c"] < df["session"].map(day_o)
        return df["session"].map(distrib).astype(bool) & ten & below_open
