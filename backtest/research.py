"""Run backtests: the live sleeve (faithful replay) and candidate strategies (lab engine), with costs,
walk-forward, a random-entry baseline and a one-time holdout. See docs/backtesting.md.

Windows (shared with the strategy lab, lab/limits.py):
  research  [2021-01-03, HOLDOUT_START)   everything may be looked at and tuned on
  holdout   [HOLDOUT_START, HOLDOUT_END)  each candidate's final pick is scored here once, never tuned on
  forward   [HOLDOUT_END, now)            live-strategy monitoring only
"""
import json
import os
import subprocess
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from agent import crypto
from lab import engine
from lab import limits as LL
from lab import stats

from . import data, metrics, replay
from .candidates import GRIDS

ROOT = Path(__file__).resolve().parent.parent
RESEARCH_START = "2021-01-03"
HOLDOUT_START, HOLDOUT_END = LL.HOLDOUT_START, LL.HOLDOUT_END
SEED = 20261128
RULES = {"15Min": "15min", "1Hour": "1h", "4Hour": "4h"}


def git_commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True,
                              timeout=10).stdout.strip()
    except Exception:
        return None


def run_record(kind, config):
    """What every result file carries so it can be reproduced: code, data snapshot, config, seed."""
    m = data.manifest()
    return {"kind": kind, "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "commit": git_commit(), "data_digest": m["digest"], "data_files": m["files"], "seed": SEED,
            "config": config}


# ---------------------------------------------------------------- live sleeve (faithful replay)

def _pre(args):
    sym, start, end, C, costs = args
    sp = data.load_spreads().get(sym)
    try:
        m1 = data.load(sym, pd.Timestamp(start) - pd.Timedelta(days=3), end)
    except FileNotFoundError:
        return None
    return replay.precompute(sym, m1, start, end, C, sp, costs)


def live(start, end, C=None, costs="base", workers=None, draws=100):
    """Replay the live sleeve on [start, end). Returns (trades, metrics dict)."""
    C = C or crypto.crypto_params(crypto.DEFAULTS)
    co = replay.COSTS[costs] if isinstance(costs, str) else costs
    with ProcessPoolExecutor(workers or min(8, os.cpu_count() or 2)) as ex:
        coins = [c for c in ex.map(_pre, [(s, start, end, C, co) for s in C["crypto_symbols"]]) if c is not None]
    trades = replay.simulate(coins, C, co)
    base = replay.random_entries(coins, trades, C, co, draws, SEED) if draws and trades else None
    m = metrics.summarize(trades, start, end, C["crypto_position_pct"], baseline=base)
    m["by_year"] = metrics.by_period(trades)
    m["exits"] = metrics.exits(trades)
    m["by_coin"] = {s: len([t for t in trades if t.symbol == s]) for s in C["crypto_symbols"]}
    m["signals"] = {c.symbol: int(c.ok.sum()) for c in coins}
    m["blocked_by_spread"] = {c.symbol: float((2 * c.quote_half > C["crypto_max_spread_pct"]).mean())
                              for c in coins}
    return trades, m


# ---------------------------------------------------------------- candidates (lab engine + real costs)

_BARS = {}


def bars(timeframe, symbols=LL.SYMBOLS):
    """{symbol: bars} at a lab timeframe, built from the 1-minute cache (memoised per process)."""
    if timeframe not in _BARS:
        out = {}
        for s in symbols:
            try:
                out[s] = data.resample(data.load(s), RULES[timeframe])
            except FileNotFoundError:
                continue
        _BARS[timeframe] = out
    return _BARS[timeframe]


def half_spread_at(sym, times, spreads, co, raw=False):
    """Half spread at each time (that month's sampled median), x the stress multiplier unless raw."""
    mult = 1.0 if raw else co.spread_mult
    sp = spreads.get(sym)
    per = pd.DatetimeIndex(times).tz_localize(None).to_period("M")
    if sp is None or not len(sp):
        return np.full(len(per), co.default_spread / 2) * mult
    full = sp.reindex(pd.period_range(min(sp.index.min(), per.min()), max(sp.index.max(), per.max()), freq="M"))
    full = full.ffill().bfill()
    return per.map(full.to_dict()).to_numpy(float) / 2 * mult


def cost_trades(trades, co, spreads, max_spread):
    """Re-price lab-engine trades with fee + slippage + that month's half spread, each side. Trades in a
    month whose spread is above `max_spread` are dropped, as the live sleeve would skip them."""
    out = []
    by = {}
    for t in trades:
        by.setdefault(t.symbol, []).append(t)
    for sym, ts in by.items():
        times = [pd.Timestamp(t.entry_time) for t in ts]
        hs = half_spread_at(sym, times, spreads, co)
        rawhs = half_spread_at(sym, times, spreads, co, raw=True)
        for t, h, rh in zip(ts, hs, rawhs):
            if max_spread is not None and 2 * rh > max_spread:
                continue
            c = co.fee + co.slippage + h
            out.append(replace(t, net_ret=float(engine.net(t.entry_px, t.exit_px, c))))
    out.sort(key=lambda t: t.entry_time)
    return out


def run_candidate(strat, start, end, co, spreads, max_spread):
    b = bars(strat.timeframe)
    raw = engine.run(strat, b, start, end, cost=0.0)
    return cost_trades(raw, co, spreads, max_spread)


def random_baseline(strat, start, end, trades, co, spreads, max_spread, draws, seed):
    """Random entries per coin (same count), same exits, same costs and spread filter."""
    rng = np.random.default_rng(seed)
    b = bars(strat.timeframe)
    a_, e_ = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    count = {}
    for t in trades:
        count[t.symbol] = count.get(t.symbol, 0) + 1
    prep = {}
    for sym, n in count.items():
        df = b[sym]
        df = df[df.index < e_]
        first, last = int(df.index.searchsorted(a_)), len(df) - 1
        hs = half_spread_at(sym, df.index, spreads, co)
        rawhs = half_spread_at(sym, df.index, spreads, co, raw=True)
        ok = np.arange(len(df))
        ok = ok[(ok >= first) & (ok < last)]
        if max_spread is not None:
            ok = ok[2 * rawhs[ok] <= max_spread]
        if len(ok):
            prep[sym] = (n, ok, last, hs, *(df[k].to_numpy(float) for k in ("o", "h", "l", "c")))
    means = []
    for _ in range(draws):
        rets = []
        for sym, (n, ok, last, hs, o, h, l, c) in prep.items():
            for k in rng.choice(ok, size=n):
                j, px, _ = engine.exit_for(o, h, l, c, int(k), strat.stop_pct, strat.tp_pct, int(strat.max_hold_bars), last)
                rets.append(engine.net(o[k], px, co.fee + co.slippage + hs[k]))
        means.append(float(np.mean(rets)) if rets else 0.0)
    return np.array(means)


def folds(start=RESEARCH_START, end=HOLDOUT_START, first_test="2022-01-01", months=6):
    """Walk-forward folds: train on everything before each test window (expanding), test on the window."""
    out = []
    a = pd.Timestamp(first_test)
    end = pd.Timestamp(end)
    while a < end:
        b = min(a + pd.DateOffset(months=months), end)
        out.append((start, a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d")))
        a = b
    return out


def evaluate(name, costs="base", max_spread=None, draws=200, min_train_trades=30, holdout=True):
    """Full evaluation of one candidate family: plateau grid, walk-forward, random baseline, holdout."""
    cls, grid = GRIDS[name]
    co = replay.COSTS[costs]
    spreads = data.load_spreads()
    strats = [cls(**p) for p in grid]
    # 1. grid on the whole research window (the plateau view)
    full = []
    for s in strats:
        tr = run_candidate(s, RESEARCH_START, HOLDOUT_START, co, spreads, max_spread)
        r = np.array([t.net_ret for t in tr])
        full.append({"params": s.params, "trades": len(tr), "mean": float(r.mean()) if len(r) else 0.0,
                     "win_rate": float((r > 0).mean()) if len(r) else 0.0,
                     "sharpe": stats.summary(r)["sharpe"], "_trades": tr})
    # 2. walk-forward: pick the best on the training data, score the next window
    oos, wf = [], []
    for tr_a, te_a, te_b in folds():
        best, best_m = None, -1e9
        for s, g in zip(strats, full):
            ts = [t for t in g["_trades"] if pd.Timestamp(t.entry_time) < pd.Timestamp(te_a, tz="UTC")]
            if len(ts) < min_train_trades:
                continue
            m = float(np.mean([t.net_ret for t in ts]))
            if m > best_m:
                best, best_m = s, m
        if best is None:
            wf.append({"test": [te_a, te_b], "picked": None, "trades": 0, "mean": 0.0})
            continue
        g = full[strats.index(best)]
        ts = [t for t in g["_trades"] if pd.Timestamp(te_a, tz="UTC") <= pd.Timestamp(t.entry_time) < pd.Timestamp(te_b, tz="UTC")]
        oos += ts
        wf.append({"test": [te_a, te_b], "picked": best.params, "train_mean": best_m, "trades": len(ts),
                   "mean": float(np.mean([t.net_ret for t in ts])) if ts else 0.0})
    oos_start = folds()[0][1]
    oos_m = metrics.summarize(oos, oos_start, HOLDOUT_START, 0.05)
    # random baseline for the walk-forward trades, using each fold's picked rules
    base = []
    if oos and draws:
        per_fold = []
        for f in wf:
            if not f["picked"] or not f["trades"]:
                continue
            s = cls(**f["picked"])
            ts = [t for t in oos if f["test"][0] <= t.entry_time[:10] < f["test"][1]]
            per_fold.append(random_baseline(s, f["test"][0], f["test"][1], ts, co, spreads, max_spread, draws,
                                            SEED + len(per_fold)) * len(ts))
        n = sum(f["trades"] for f in wf)
        base = np.sum(per_fold, axis=0) / n if per_fold else np.array([])
        oos_m["random_mean"] = float(np.mean(base)) if len(base) else 0.0
        oos_m["random_p"] = stats.random_p(oos_m["mean"], base) if len(base) else 1.0
    # 3. final pick on the whole research window, scored on the holdout once
    eligible = [g for g in full if g["trades"] >= min_train_trades] or full
    pick = max(eligible, key=lambda g: g["mean"])
    sharpes = [g["sharpe"] for g in full]
    ps = stats.summary([t.net_ret for t in pick["_trades"]])
    d, sr0 = stats.dsr(ps, len(full), sharpes)
    out = {"name": name, "costs": co.to_dict(), "max_spread": max_spread,
           "grid": [{k: v for k, v in g.items() if k != "_trades"} for g in full],
           "walk_forward": wf, "oos": oos_m, "oos_by_year": metrics.by_period(oos),
           "pick": pick["params"], "pick_research": {k: v for k, v in pick.items() if k != "_trades"},
           "pick_dsr": d, "pick_dsr_bar": sr0}
    if holdout:
        s = cls(**pick["params"])
        ht = run_candidate(s, HOLDOUT_START, HOLDOUT_END, co, spreads, max_spread)
        hb = random_baseline(s, HOLDOUT_START, HOLDOUT_END, ht, co, spreads, max_spread, draws, SEED + 99) if ht else []
        out["holdout"] = metrics.summarize(ht, HOLDOUT_START, HOLDOUT_END, 0.05, baseline=hb if len(hb) else None)
    return out


def lookahead_check(name, probes=10):
    """Truncation probe (lab.engine.lookahead_probe) on every grid point, on one coin."""
    cls, grid = GRIDS[name]
    out = 0
    for p in grid:
        s = cls(**p)
        df = bars(s.timeframe)["BTC/USD"]
        df = df[(df.index >= "2024-01-01") & (df.index < "2024-04-01")]
        out += engine.lookahead_probe(s, df, probes, SEED)
    return out


def save(obj, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    def default(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, tuple):
            return list(o)
        if hasattr(o, "to_dict"):
            return o.to_dict()
        return str(o)
    path.write_text(json.dumps(obj, indent=1, default=default))
    return path
