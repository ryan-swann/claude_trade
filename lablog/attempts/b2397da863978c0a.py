from lab.plugin import Strategy


class Plugin(Strategy):
    name = "quiet_dip_reversion_1h"
    hypothesis = ("A coin that slides more than 3% over six hours on below-normal volume has no forced sellers behind it, "
                  "so market makers refill the book and the drift reverts; buying the first green 1H bar after such a drift "
                  "should beat random entries after 0.30% costs per side.")
    source = "docs/strategy-ideas.md S13 quiet_drop_reversion (Paleologo, microstructure), adapted to crypto 1Hour"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.04, 24

    def entries(self, df):
        ret6 = df["c"] / df["c"].shift(6) - 1
        vol6 = df["v"].rolling(6).mean()
        vol_base = df["v"].rolling(96).mean()
        green = df["c"] > df["o"]
        return (ret6 < -0.03) & (vol6 < 0.7 * vol_base) & green
