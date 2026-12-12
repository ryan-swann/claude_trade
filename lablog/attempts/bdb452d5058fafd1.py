from lab.plugin import Strategy


class Plugin(Strategy):
    name = "prior_high_sweep_fail_short"
    hypothesis = ("Many traders put buy stops just above the prior session's high. A 15-minute bar that pokes "
                  "through that level by less than 1% and then closes red back below it has swept those stops "
                  "and trapped breakout buyers, so the price tends to fall for the next few hours.")
    source = "own idea: liquidity sweep / failed breakout at a widely watched level (Narang, microstructure)"
    asset = "stock"
    side = "short"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 12

    def entries(self, df):
        g = df.groupby("session")
        prior_high = df["session"].map(g["h"].max().shift(1))
        ix = df.index.tz_convert("America/New_York")
        mins = ix.hour * 60 + ix.minute
        in_window = (mins >= 600) & (mins <= 870)          # 10:00 to 2:30 ET
        poke = (df["h"] > prior_high) & (df["h"] < prior_high * 1.01)
        fail = (df["c"] < prior_high) & (df["c"] < df["o"])
        return poke & fail & in_window
