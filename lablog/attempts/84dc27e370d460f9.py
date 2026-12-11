from lab.plugin import Strategy


class Plugin(Strategy):
    name = "red_bar_streak_exhaust_15m"
    hypothesis = ("After four straight red 15-minute bars inside one session, with price still below session VWAP, "
                  "the first green bar marks the end of forced intraday selling (stops and de-risking flows are "
                  "finished for the moment); buying it captures a 1.5% bounce toward VWAP before the sellers return.")
    source = "own idea: intraday bar-sequence exhaustion (streak within a session), not a day-level streak or a VWAP-distance reversion"
    asset = "stock"
    side = "long"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.01, 0.015, 8

    def entries(self, df):
        session = df["session"]
        red = (df["c"] < df["o"]).astype(int)
        blocks = (1 - red).groupby(session).cumsum()
        streak = red.groupby([session, blocks]).cumsum()
        prev_streak = streak.shift(1).where(session == session.shift(1), 0)
        typical = (df["h"] + df["l"] + df["c"]) / 3
        vwap = (typical * df["v"]).groupby(session).cumsum() / df["v"].groupby(session).cumsum()
        et = df.index.tz_convert("America/New_York")
        minutes = et.hour * 60 + et.minute
        green = df["c"] > df["o"]
        return (prev_streak >= 4) & green & (df["c"] < vwap) & (minutes >= 600) & (minutes <= 900)
