from lab.plugin import Strategy


class Plugin(Strategy):
    name = "smooth_momentum_1h"
    hypothesis = ("Momentum built from many small up days is under-noticed by retail traders (frog-in-the-pan), "
                  "so it persists more than momentum from one jump. Buy when the 20-day return exceeds 15% and "
                  "at least 12 of those 20 days were up.")
    source = "own idea: Da, Gurun, Warachka (2014) information discreteness applied to time-series momentum"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.10, 72

    def entries(self, df):
        d = df[df.index.hour == 23]["c"]
        ok = (d / d.shift(20) - 1 > 0.15) & ((d.diff() > 0).astype(float).rolling(20).sum() >= 12)
        return ok.reindex(df.index, fill_value=False).astype(bool)
