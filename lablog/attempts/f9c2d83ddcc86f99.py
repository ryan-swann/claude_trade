from lab.plugin import Strategy


class Plugin(Strategy):
    name = "us_open_volume_surge_1h"
    hypothesis = ('When US equity cash trading opens (13:30 UTC), crypto volume jumps as equity-linked flow arrives. '
                  'A green 13:00 UTC hour on more than 2x its recent average volume that closes in its top 30% shows buyers '
                  'taking control at the handoff, and the move tends to carry for a few hours into the afternoon session. '
                  'A 3% target is needed to clear 0.6% round-trip costs.')
    source = "intraday seasonality (US session flows); volume confirmation (Narang data-driven alphas); docs/strategy-ideas.md C9 angle"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.03, 6

    def entries(self, df):
        vol_base = df["v"].rolling(24).mean().shift(1)
        rng = (df["h"] - df["l"]).where(df["h"] > df["l"])
        close_top = (df["c"] - df["l"]) >= 0.7 * rng
        green = df["c"] > df["o"]
        us_open_hour = df.index.hour == 13
        return us_open_hour & green & close_top & (df["v"] > 2 * vol_base)
