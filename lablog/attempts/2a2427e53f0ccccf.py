import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "mtf_rsi_dip_15m"
    hypothesis = ("A 15-minute RSI(14) recovering back above 30 is a dip that buyers absorb only when the 4-hour trend is up; "
                  "gating on the completed 4-hour bar's close above its 50-bar mean filters out falling knives, so the edge survives 0.6% costs.")
    source = "multi-timeframe filter (crypto family list); Narang trend filter; docs/strategy-ideas.md C6 (trend filter)"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.03, 96

    def entries(self, df):
        c = df["c"]
        h4 = c.resample("4h").last().dropna()
        trend4 = (h4 > h4.rolling(50).mean()).shift(1, fill_value=False)
        trend = trend4.reindex(df.index, method="ffill").fillna(False).astype(bool)
        delta = c.diff()
        gain = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
        loss = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
        rsi = 100 - 100 / (1 + gain / loss.replace(0, float("nan")))
        cross_up = (rsi.shift(1) < 30) & (rsi >= 30)
        return cross_up & trend
