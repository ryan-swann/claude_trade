"""Reference backtest engine for lab plugins: long only, next-bar entry, costs on both sides.

This is the seam for the shared backtest harness: anything with the signature of `run` and the
same Trade fields can replace it. Conventions (conservative on purpose):
- A signal on bar i enters at bar i+1's open. Nothing from bar i+1 or later is visible to `entries`.
- Exits: stop if the bar's low reaches it (at the stop, or the open if it gapped through), else target
  if the high reaches it (at the target, or the open if it gapped through). Stop and target on the
  same bar count as the stop. Time stop at the close of bar entry+max_hold_bars-1.
- One position per symbol; signals while in a position are ignored.
- net_ret = exit*(1-cost) / (entry*(1+cost)) - 1, cost = fee + slippage per side.
- Short (stock plugins only): stop above, target below; net_ret = (entry*(1-cost) - exit*(1+cost)) / entry.
- Stock plugins: entries only on bars starting 9:35 AM to 3:30 PM ET, and every position exits at the
  close of the day's last bar starting at or before 3:40 PM ET ("eod"). Costs from stock_limits.
"""
from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

from . import limits, stock_limits

ET = "America/New_York"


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


def cost_for(strategy):
    return stock_limits.STOCK_COST_PER_SIDE if getattr(strategy, "asset", "crypto") == "stock" else limits.COST_PER_SIDE


def session_plan(strategy, idx):
    """(allowed entry mask, last usable bar per bar) for stock plugins; (None, None) for crypto."""
    if getattr(strategy, "asset", "crypto") != "stock" or not len(idx):
        return None, None
    loc = idx.tz_convert(ET)
    hm = loc.hour * 60 + loc.minute
    a, b = stock_limits.ENTRY_START, stock_limits.ENTRY_END
    allowed = (hm >= a[0] * 60 + a[1]) & (hm < b[0] * 60 + b[1])
    day = np.asarray(loc.normalize().asi8)
    ok_exit = hm <= stock_limits.LAST_EXIT_BAR[0] * 60 + stock_limits.LAST_EXIT_BAR[1]
    last = np.full(len(idx), -1, dtype=np.int64)
    pos = np.arange(len(idx))
    cand = np.where(ok_exit, pos, -1)
    # last allowed exit bar of each session day, broadcast to every bar of that day
    starts = np.r_[0, np.flatnonzero(day[1:] != day[:-1]) + 1]
    ends = np.r_[starts[1:], len(idx)]
    for s0, e0 in zip(starts, ends):
        m = cand[s0:e0].max()
        last[s0:e0] = m
    return np.asarray(allowed), last


def exit_for(o, h, l, c, k, stop_pct, tp_pct, max_hold, last, side="long"):
    """Exit (index, price, reason) for an entry at bar k's open. `last` is the final usable bar index."""
    entry = o[k]
    end = min(k + max_hold - 1, last)
    lo, hi = l[k:end + 1], h[k:end + 1]
    if side == "short":
        stop, tp = entry * (1 + stop_pct), entry * (1 - tp_pct)
        hit_stop, hit_tp = hi >= stop, lo <= tp
        i_stop = int(np.argmax(hit_stop)) if hit_stop.any() else None
        i_tp = int(np.argmax(hit_tp)) if hit_tp.any() else None
        if i_stop is not None and (i_tp is None or i_stop <= i_tp):
            j = k + i_stop
            return j, max(o[j], stop) if j > k else stop, "stop"
        if i_tp is not None:
            j = k + i_tp
            return j, min(o[j], tp) if j > k else tp, "target"
        return end, c[end], "time" if end == k + max_hold - 1 else "window end"
    stop, tp = entry * (1 - stop_pct), entry * (1 + tp_pct)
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


def net(entry, exit_px, cost=limits.COST_PER_SIDE, side="long"):
    if side == "short":
        return (entry * (1 - cost) - exit_px * (1 + cost)) / entry
    return exit_px * (1 - cost) / (entry * (1 + cost)) - 1


def run(strategy, bars_by_symbol, start, end, cost=None):
    """Backtest one strategy on [start, end). bars_by_symbol: {symbol: DataFrame}. Returns [Trade]."""
    start, end = _ts(start), _ts(end)
    cost = cost_for(strategy) if cost is None else cost
    side = getattr(strategy, "side", "long")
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
        allowed, day_last = session_plan(strategy, idx)
        busy_until = -1
        cand = np.flatnonzero(sig[:-1])
        for i in cand:
            k = i + 1
            if k < first or k <= busy_until:
                continue
            lk = last
            if allowed is not None:
                if not allowed[k] or day_last[k] < k:
                    continue
                lk = int(day_last[k])
            j, px, why = exit_for(o, h, l, c, k, strategy.stop_pct, strategy.tp_pct, int(strategy.max_hold_bars), lk, side)
            if allowed is not None and why == "window end" and lk < last:
                why = "eod"
            trades.append(Trade(sym, idx[k].isoformat(), idx[j].isoformat(), float(o[k]), float(px),
                                float(net(o[k], px, cost, side)), why))
            busy_until = j
    trades.sort(key=lambda t: t.entry_time)
    return trades


def random_baseline(strategy, bars_by_symbol, start, end, trades, draws, seed, cost=None):
    """Mean net return of `draws` sets of random entries: same count per symbol, same exits.

    Random entries in a rising market make money too; beating this means the timing adds something.
    """
    start, end = _ts(start), _ts(end)
    cost = cost_for(strategy) if cost is None else cost
    side = getattr(strategy, "side", "long")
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
        allowed, day_last = session_plan(strategy, df.index)
        pool = np.arange(first, last)
        if allowed is not None:   # stocks: random entries only where the strategy could have entered
            pool = pool[allowed[pool] & (day_last[pool] >= pool)]
        if not len(pool):
            continue
        lasts = day_last if day_last is not None else None
        prepared[sym] = (n, pool, last, lasts, *(df[k].to_numpy(float) for k in ("o", "h", "l", "c")))
    means = []
    for _ in range(draws):
        rets = []
        for sym, (n, pool, last, lasts, o, h, l, c) in prepared.items():
            # crypto keeps rng.integers so past logged results reproduce exactly
            ks = rng.choice(pool, size=n) if lasts is not None else rng.integers(pool[0], last, size=n)
            for k in ks:
                lk = int(lasts[k]) if lasts is not None else last
                j, px, _ = exit_for(o, h, l, c, int(k), strategy.stop_pct, strategy.tp_pct, int(strategy.max_hold_bars), lk, side)
                rets.append(net(o[k], px, cost, side))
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
