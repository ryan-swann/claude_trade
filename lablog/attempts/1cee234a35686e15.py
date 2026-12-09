from lab.plugin import Strategy


class Plugin(Strategy):
    name = "nr7_expansion_breakout_4h"
    hypothesis = ('On 4-hour bars, a bar whose range is the narrowest of the last 7 (NR7) marks a volatility '
                  'squeeze; when the next bar closes above that squeeze bar\'s high while price is above its '
                  '50-bar mean, the expansion is a trend resuming, so buying it beats random entries after costs.')
    source = "Crabel, narrow range (NR7) expansion; volatility compression family, docs/strategy-ideas.md C5 (range-based variant)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 18

    def entries(self, df):
        rng = df["h"] - df["l"]
        nr7 = rng == rng.rolling(7).min()              # bar t is the narrowest range of bars t-6..t
        expansion = (df["c"] > df["h"].shift(1)) & (df["c"] > df["c"].rolling(50).mean())
        cond = nr7.shift(1, fill_value=False) & expansion   # squeeze bar t-1, expansion bar t (both completed)
        return cond & ~cond.shift(1, fill_value=False)
