"""Candidate crypto strategies, written to the strategy lab's plugin interface (lab/plugin.py).

Each is a `lab.plugin.Strategy`: `entries(df)` returns True on a bar to buy at the NEXT bar's open,
and the engine handles the stop, target and time stop. `GRIDS` lists the few parameter values each one
is tried with: few on purpose, since every extra variant is one more chance to fit noise.

Indicators from a coarser timeframe (the 1-hour EMA on 15-minute bars) are only used once their bar has
closed (`_from_coarser`), so nothing peeks ahead; `lab.engine.lookahead_probe` checks that.
"""
import numpy as np
import pandas as pd

from agent import crypto
from lab.plugin import Strategy

LIVE = crypto.DEFAULTS
WINDOW_BARS = 160        # the live code sees 40 hours of 15-minute bars


def windowed_ema(close, n, window=WINDOW_BARS):
    """The live `crypto.ema` over the last `window` closes, for every bar at once.

    Live seeds the EMA with the first close it was handed (40h ago), so it is a finite-window EMA,
    not pandas' infinite one: ema_t = sum_{i<W-1} a(1-a)^i c_{t-i} + (1-a)^(W-1) c_{t-W+1}.
    """
    c = np.asarray(close, float)
    a = 2 / (n + 1)
    w = window
    kern = a * (1 - a) ** np.arange(w - 1)
    out = np.full(len(c), np.nan)
    if len(c) < w:
        return out
    conv = np.convolve(c, kern, mode="full")[:len(c)]          # conv[t] = sum_i kern[i] c[t-i]
    tail = (1 - a) ** (w - 1) * np.concatenate([np.full(w - 1, np.nan), c[:len(c) - w + 1]])
    out = conv + tail
    out[: w - 1] = np.nan
    return out


def _from_coarser(df, rule, fn):
    """fn(coarse bars) -> Series on the coarse index; returned on df's index, only after each coarse bar closes."""
    coarse = df.resample(rule, label="left", closed="left").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna(subset=["o"])
    val = fn(coarse)
    val.index = val.index + pd.Timedelta(rule)                  # known when the coarse bar closes
    step = df.index[1] - df.index[0] if len(df) > 1 else pd.Timedelta(minutes=15)
    out = val.reindex(df.index + step, method="ffill")          # a fine bar closes at index + step
    out.index = df.index
    return out


def breakout_parts(df, breakout_bars, vol_mult, ema_bars):
    """The live breakout signal, vectorised (no news): price above the 40h-window EMA, close above the
    prior `breakout_bars` high, and the last two bars' average volume >= vol_mult x the prior average."""
    c, h, v = df["c"], df["h"], df["v"]
    prior_high = h.shift(1).rolling(breakout_bars).max()
    avg_v = v.shift(1).rolling(breakout_bars).mean()
    num, den = ((v + v.shift(1)) / 2).to_numpy(float), avg_v.to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        vm = pd.Series(np.where(den > 0, num / np.where(den > 0, den, 1.0), 0.0), index=df.index)
    ema = pd.Series(windowed_ema(c.to_numpy(), ema_bars), index=df.index)
    return (c > ema), (c > prior_high) & (vm >= vol_mult)


class LiveBreakout(Strategy):
    name = "live_breakout"
    hypothesis = ("The live sleeve's rule: a 6-hour high on 1.5x volume above the 24-hour EMA starts a move "
                  "big enough to clear fees, because breakouts on volume attract follow-through buying.")
    source = "agent/crypto.py"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = LIVE["crypto_stop_pct"], LIVE["crypto_tp_pct"], LIVE["crypto_max_hold_hours"] * 4

    def __init__(self, breakout_bars=LIVE["crypto_breakout_bars"], vol_mult=LIVE["crypto_min_vol_mult"],
                 ema_bars=LIVE["crypto_ema_bars"]):
        self.params = {"breakout_bars": breakout_bars, "vol_mult": vol_mult, "ema_bars": ema_bars}

    def entries(self, df):
        trend, brk = breakout_parts(df, **self.params)
        return trend & brk


class Ema1hBreakout(Strategy):
    name = "ema1h_breakout"
    hypothesis = ("Same breakout, but only when price is above the 1-hour 100 EMA (a ~4-day trend), which "
                  "filtered out most losing breakouts in the Reddit stock backtest.")
    source = "Reddit strategy evaluation (1H 100 EMA trend filter)"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = LIVE["crypto_stop_pct"], LIVE["crypto_tp_pct"], LIVE["crypto_max_hold_hours"] * 4

    def __init__(self, ema_1h=100, breakout_bars=24, vol_mult=1.5):
        self.params = {"ema_1h": ema_1h, "breakout_bars": breakout_bars, "vol_mult": vol_mult}

    def entries(self, df):
        p = self.params
        _, brk = breakout_parts(df, p["breakout_bars"], p["vol_mult"], LIVE["crypto_ema_bars"])
        ema = _from_coarser(df, "1h", lambda x: x["c"].ewm(span=p["ema_1h"], adjust=False).mean())
        last_1h = _from_coarser(df, "1h", lambda x: x["c"])
        return brk & (last_1h > ema) & (df["c"] > ema)


class Momentum1h(Strategy):
    name = "momentum_1h"
    hypothesis = ("Time-series momentum: coins up strongly over the last day while above their 100-hour EMA "
                  "keep drifting up for a day or two (trend persistence in crypto).")
    source = "docs/books (trend following / time-series momentum)"
    timeframe = "1Hour"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.06, 48

    def __init__(self, lookback=24, threshold=0.04):
        self.params = {"lookback": lookback, "threshold": threshold}

    def entries(self, df):
        p = self.params
        c = df["c"]
        mom = c / c.shift(p["lookback"]) - 1
        ema = c.ewm(span=100, adjust=False).mean()
        fresh = (mom > p["threshold"]) & ~(mom.shift(1) > p["threshold"])   # first bar over the line
        return fresh & (c > ema)


class Donchian4h(Strategy):
    name = "donchian_4h"
    hypothesis = ("A close above the highest high of the last N 4-hour bars (days of range) in an uptrend "
                  "marks a regime break that runs further than intraday noise.")
    source = "Classic Donchian channel breakout (turtle rules)"
    timeframe = "4Hour"
    stop_pct, tp_pct, max_hold_bars = 0.05, 0.10, 18

    def __init__(self, n=20, stop_tp=(0.05, 0.10)):
        self.params = {"n": n, "stop_tp": stop_tp}
        self.stop_pct, self.tp_pct = stop_tp

    def entries(self, df):
        c = df["c"]
        hi = df["h"].shift(1).rolling(self.params["n"]).max()
        ema = c.ewm(span=50, adjust=False).mean()
        return (c > hi) & (c > ema)


class MeanReversion15m(Strategy):
    name = "mean_reversion_15m"
    hypothesis = ("Sharp 15-minute drops below the 20-bar Bollinger band snap back within hours, more so "
                  "when the bigger trend is up (liquidation wicks get bought).")
    source = "Bollinger band mean reversion"
    timeframe = "15Min"
    stop_pct, tp_pct, max_hold_bars = 0.03, 0.02, 16

    def __init__(self, k=2.5, trend_filter=True, tp_pct=0.02):
        self.params = {"k": k, "trend_filter": trend_filter, "tp_pct": tp_pct}
        self.tp_pct = tp_pct

    def entries(self, df):
        p = self.params
        c = df["c"]
        m, s = c.rolling(20).mean(), c.rolling(20).std()
        sig = c < m - p["k"] * s
        if p["trend_filter"]:
            ema = _from_coarser(df, "1h", lambda x: x["c"].ewm(span=200, adjust=False).mean())
            sig = sig & (c > ema * 0.97)       # dip, but no more than 3% under the 200-hour trend
        return sig


GRIDS = {
    "live_breakout": (LiveBreakout, [dict(breakout_bars=b, vol_mult=v, ema_bars=e)
                                     for b in (12, 24, 48) for v in (1.0, 1.5, 2.5) for e in (48, 96, 160)]),
    "ema1h_breakout": (Ema1hBreakout, [dict(ema_1h=e, breakout_bars=b, vol_mult=1.5)
                                       for e in (50, 100, 200) for b in (12, 24, 48)]),
    "momentum_1h": (Momentum1h, [dict(lookback=lb, threshold=t) for lb in (12, 24, 48) for t in (0.02, 0.04, 0.06)]),
    "donchian_4h": (Donchian4h, [dict(n=n, stop_tp=st) for n in (10, 20, 40) for st in ((0.03, 0.06), (0.05, 0.10))]),
    "mean_reversion_15m": (MeanReversion15m, [dict(k=k, trend_filter=tf, tp_pct=tp) for k in (2.0, 2.5, 3.0)
                                              for tf in (True, False) for tp in (0.015, 0.025)]),
}
