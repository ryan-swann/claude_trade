from lab.plugin import Strategy


class Plugin(Strategy):
    name = "morning_spike_fade"
    asset = "stock"
    side = "short"
    hypothesis = ("A stock that runs more than 1.5% above its session open in the morning and then closes back below "
                  "the open has failed its push: the late chasers are trapped and the open becomes resistance. "
                  "Selling the first such bar after 10:00 ET, on a cost of 0.10% round trip, can clear the 1.5% target.")
    source = "trading folklore (failed opening push, open as resistance); a different reference level from orb_fail_reversal"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        loc = df.index.tz_convert("America/New_York")
        after_ten = (loc.hour * 60 + loc.minute) >= 600
        s = df["session"]
        sess_open = df["o"].groupby(s).transform("first")
        spiked = df["h"].groupby(s).cummax() >= sess_open * 1.015
        back_under = (df["c"] < sess_open) & (df["c"] < df["o"])
        cond = after_ten & spiked & back_under
        first = cond.astype(int).groupby(s).cumsum() == 1
        return cond & first
