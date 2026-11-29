"""Plain-language metrics for a list of trades. Every number here is explained in docs/backtesting.md.

Trades need `entry_time`, `exit_time` (ISO strings) and `net_ret` (return after all costs). Dollar P/L
on the account (`pl`) is optional; when missing it is `net_ret * position_pct * equity`.
"""
import math

import numpy as np
import pandas as pd

from lab import stats


def summarize(trades, start, end, position_pct=0.05, equity=100_000.0, baseline=None):
    """One dict of headline numbers.

    - trades, win_rate, mean (average net return per trade), median
    - profit_factor: gross wins / gross losses (above 1 means it made money)
    - total_pct: account return over the window, as % of equity, if each trade is position_pct of equity
    - ann_pct: that return per year; sharpe: annualised from daily account P/L (0 on flat days)
    - max_dd_pct: worst peak-to-trough fall of the account, % of equity
    - exposure: share of the time at least one position was open
    - random_p: share of random-entry runs that did at least as well (when a baseline is given)
    """
    start, end = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    r = np.array([t.net_ret for t in trades], float)
    s = stats.summary(r)
    pl = np.array([getattr(t, "pl", None) if getattr(t, "pl", None) is not None else t.net_ret * position_pct * equity
                   for t in trades], float)
    days = pd.date_range(start.normalize(), end.normalize(), freq="D", inclusive="left")
    if len(trades):
        ex = pd.to_datetime([t.exit_time for t in trades], utc=True).normalize()
        daily = pd.Series(pl, index=ex).groupby(level=0).sum().reindex(days, fill_value=0.0)
    else:
        daily = pd.Series(0.0, index=days)
    eq = daily.cumsum()
    dd = float((eq.cummax().clip(lower=0) - eq).max()) if len(eq) else 0.0
    years = max((end - start).days / 365.25, 1e-9)
    sharpe = float(daily.mean() / daily.std() * math.sqrt(365)) if daily.std() > 0 else 0.0
    wins, losses = r[r > 0].sum(), -r[r <= 0].sum()
    busy = 0.0
    if len(trades):
        iv = sorted((pd.Timestamp(t.entry_time), pd.Timestamp(t.exit_time)) for t in trades)
        cur_a, cur_b = iv[0]
        for a, b in iv[1:]:
            if a > cur_b:
                busy += (cur_b - cur_a).total_seconds()
                cur_a, cur_b = a, b
            else:
                cur_b = max(cur_b, b)
        busy += (cur_b - cur_a).total_seconds()
    out = {
        "trades": int(s["trades"]), "win_rate": s["win_rate"], "mean": s["mean"],
        "median": float(np.median(r)) if len(r) else 0.0,
        "profit_factor": float(wins / losses) if losses > 0 else (float("inf") if wins > 0 else 0.0),
        "total_pct": float(eq.iloc[-1] / equity) if len(eq) else 0.0,
        "ann_pct": float(eq.iloc[-1] / equity / years) if len(eq) else 0.0,
        "sharpe": sharpe, "max_dd_pct": dd / equity,
        "trades_per_month": s["trades"] / (years * 12),
        "exposure": busy / max((end - start).total_seconds(), 1),
        "per_trade_sharpe": s["sharpe"], "psr0": stats.psr(s["sharpe"], 0.0, s["trades"], s["skew"], s["kurt"]),
    }
    if baseline is not None and len(baseline):
        out["random_mean"] = float(np.mean(baseline))
        out["random_p"] = stats.random_p(s["mean"], baseline)
    return out


def by_period(trades, freq="YE"):
    """Mean net return and count per calendar period (default: year), by entry time."""
    if not trades:
        return []
    df = pd.DataFrame({"t": pd.to_datetime([t.entry_time for t in trades], utc=True),
                       "r": [t.net_ret for t in trades]})
    g = df.groupby(df["t"].dt.year if freq == "YE" else df["t"].dt.to_period(freq))
    return [{"period": str(k), "trades": int(len(v)), "mean": float(v["r"].mean()),
             "win_rate": float((v["r"] > 0).mean()), "sum": float(v["r"].sum())} for k, v in g]


def exits(trades):
    out = {}
    for t in trades:
        k = t.exit_reason.split(" after")[0]
        out[k] = out.get(k, 0) + 1
    return out


def fmt(m):
    """One line for logs and PR comments."""
    s = (f"{m['trades']} trades, win {m['win_rate']:.0%}, avg {m['mean']:+.2%}/trade, "
         f"account {m['total_pct']:+.2%} ({m['ann_pct']:+.2%}/yr), max DD {m['max_dd_pct']:.2%}, "
         f"Sharpe {m['sharpe']:.2f}, PF {m['profit_factor']:.2f}")
    if "random_p" in m:
        s += f", random avg {m['random_mean']:+.2%} (p={m['random_p']:.2f})"
    return s
