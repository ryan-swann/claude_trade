"""Reference backtest engine for lab plugins: long only, next-bar entry, costs on both sides.

This is the seam for the shared backtest harness: anything with the signature of `run` and the
same Trade fields can replace it. Conventions (conservative on purpose):
- A signal on bar i enters at bar i+1's open. Nothing from bar i+1 or later is visible to `entries`.
- Exits: stop if the bar's low reaches it (at the stop, or the open if it gapped through), else target
  if the high reaches it (at the target, or the open if it gapped through). Stop and target on the
  same bar count as the stop. Time stop at the close of bar entry+max_hold_bars-1.
- One position per symbol; signals while in a position are ignored.
- net_ret = exit*(1-cost) / (entry*(1+cost)) - 1, cost = fee + slippage per side.
"""
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from . import limits


@dataclass
class Trade:
    symbol: str
    entry_time: str
    exit_time: str
    entry_px: float
    exit_px: float
    net_ret: float
    exit_reason: str

    def to_dict(self):
        return asdict(self)


def _ts(x):
    return pd.Timestamp(x, tz="UTC") if pd.Timestamp(x).tzinfo is None else pd.Timestamp(x).tz_convert("UTC")


def signals(strategy, df):
    """Boolean numpy array of entry signals on df, validated for shape and type."""
    out = strategy.entries(df)
    s = pd.Series(out, index=df.index) if not isinstance(out, pd.Series) else out
    if len(s) != len(df) or not s.index.equals(df.index):
        raise ValueError("entries() must return a Series on the same index as the bars")
    return s.fillna(False).astype(bool).to_numpy()


def exit_for(o, h, l, c, k, stop_pct, tp_pct, max_hold, last):
    """Exit (index, price, reason) for an entry at bar k's open. `last` is the final usable bar index."""
    entry = o[k]
    stop, tp = entry * (1 - stop_pct), entry * (1 + tp_pct)
    end = min(k + max_hold - 1, last)
    lo, hi = l[k:end + 1], h[k:end + 1]
    hit_stop, hit_tp = lo <= stop, hi >= tp
    i_stop = int(np.argmax(hit_stop)) if hit_stop.any() else None
    i_tp = int(np.argmax(hit_tp)) if hit_tp.any() else None
    if i_stop is not None and (i_tp is None or i_stop <= i_tp):
        j = k + i_stop
        return j, min(o[j], stop) if j > k else stop, "stop"
    if i_tp is not None:
        j = k + i_tp
        return j, max(o[j], tp) if j > k else tp, "target"
    return end, c[end], "time" if end == k + max_hold - 1 else "window end"


def net(entry, exit_px, cost=limits.COST_PER_SIDE):
    return exit_px * (1 - cost) / (entry * (1 + cost)) - 1


def run(strategy, bars_by_symbol, start, end, cost=limits.COST_PER_SIDE):
    """Backtest one strategy on [start, end). bars_by_symbol: {symbol: DataFrame}. Returns [Trade]."""
    start, end = _ts(start), _ts(end)
    trades = []
    for sym in strategy.symbols:
        df = bars_by_symbol.get(sym)
        if df is None or df.empty:
            continue
        df = df[df.index < end]          # the strategy never sees bars at or after `end`
        if len(df) < 3:
            continue
        sig = signals(strategy, df)
        o, h, l, c = (df[k].to_numpy(float) for k in ("o", "h", "l", "c"))
        idx = df.index
        first = int(idx.searchsorted(start))
        last = len(df) - 1
        busy_until = -1
        cand = np.flatnonzero(sig[:-1])
        for i in cand:
            k = i + 1
            if k < first or k <= busy_until:
                continue
            j, px, why = exit_for(o, h, l, c, k, strategy.stop_pct, strategy.tp_pct, int(strategy.max_hold_bars), last)
            trades.append(Trade(sym, idx[k].isoformat(), idx[j].isoformat(), float(o[k]), float(px),
                                float(net(o[k], px, cost)), why))
            busy_until = j
    trades.sort(key=lambda t: t.entry_time)
    return trades


def random_baseline(strategy, bars_by_symbol, start, end, trades, draws, seed, cost=limits.COST_PER_SIDE):
    """Mean net return of `draws` sets of random entries: same count per symbol, same exits.

    Random entries in a rising market make money too; beating this means the timing adds something.
    """
    start, end = _ts(start), _ts(end)
    rng = np.random.default_rng(seed)
    per_sym = {}
    for t in trades:
        per_sym[t.symbol] = per_sym.get(t.symbol, 0) + 1
    prepared = {}
    for sym, n in per_sym.items():
        df = bars_by_symbol[sym]
        df = df[df.index < end]
        first, last = int(df.index.searchsorted(start)), len(df) - 1
        if last - first < 2:
            continue
        prepared[sym] = (n, first, last, *(df[k].to_numpy(float) for k in ("o", "h", "l", "c")))
    means = []
    for _ in range(draws):
        rets = []
        for sym, (n, first, last, o, h, l, c) in prepared.items():
            for k in rng.integers(first, last, size=n):
                j, px, _ = exit_for(o, h, l, c, int(k), strategy.stop_pct, strategy.tp_pct, int(strategy.max_hold_bars), last)
                rets.append(net(o[k], px, cost))
        means.append(float(np.mean(rets)) if rets else 0.0)
    return np.array(means)


def lookahead_probe(strategy, df, probes, seed):
    """Recompute signals on truncated history at random cut points; any change means the plugin peeks.

    Returns the number of mismatching probes (0 is the only passing value).
    """
    if len(df) < 50:
        return 0
    full = signals(strategy, df)
    rng = np.random.default_rng(seed)
    bad = 0
    for cut in rng.integers(len(df) // 4, len(df) - 1, size=probes):
        part = signals(strategy, df.iloc[:cut + 1])
        if (part != full[:cut + 1]).any():
            bad += 1
    return bad
