"""Statistics for the gates. All Sharpe ratios here are per trade (mean / std of net trade returns).

- PSR (probabilistic Sharpe ratio): the probability that the true Sharpe is above a benchmark, given
  how many trades we have and how skewed / fat-tailed they are (Bailey & Lopez de Prado, 2012).
- DSR (deflated Sharpe ratio): PSR against the Sharpe you would expect from the *best of N* useless
  strategies. The more ideas the loop has tried, the higher that bar (Bailey & Lopez de Prado, 2014).
  This is the loop's defence against finding winners by luck; see docs/lab.md.
"""
import math
from statistics import NormalDist

import numpy as np
import pandas as pd

N01 = NormalDist()
EULER_GAMMA = 0.5772156649015329


def summary(rets):
    r = np.asarray(rets, float)
    n = len(r)
    if n == 0:
        return {"trades": 0, "mean": 0.0, "std": 0.0, "sharpe": 0.0, "win_rate": 0.0, "total": 0.0,
                "skew": 0.0, "kurt": 3.0, "max_dd": 0.0}
    sd = float(r.std(ddof=1)) if n > 1 else 0.0
    mean = float(r.mean())
    if sd > 0 and n > 2:
        z = (r - mean) / sd
        skew, kurt = float((z ** 3).mean()), float((z ** 4).mean())
    else:
        skew, kurt = 0.0, 3.0
    return {"trades": n, "mean": mean, "std": sd, "sharpe": mean / sd if sd > 0 else 0.0,
            "win_rate": float((r > 0).mean()), "total": float(r.sum()), "skew": skew, "kurt": kurt,
            "max_dd": max_drawdown(r)}


def max_drawdown(rets):
    """Largest peak-to-trough fall of the cumulative sum of trade returns (in return units)."""
    r = np.asarray(rets, float)
    if not len(r):
        return 0.0
    eq = np.concatenate([[0.0], np.cumsum(r)])
    return float((np.maximum.accumulate(eq) - eq).max())


def psr(sr, sr0, n, skew=0.0, kurt=3.0):
    if n < 3:
        return 0.0
    denom = 1 - skew * sr + (kurt - 1) / 4 * sr ** 2
    if denom <= 0:
        return 0.0
    return N01.cdf((sr - sr0) * math.sqrt(n - 1) / math.sqrt(denom))


def expected_max_sharpe(n_trials, var_sr):
    """Expected best Sharpe among n_trials strategies with zero true Sharpe and Sharpe variance var_sr."""
    if n_trials <= 1 or var_sr <= 0:
        return 0.0
    a = N01.inv_cdf(1 - 1 / n_trials)
    b = N01.inv_cdf(1 - 1 / (n_trials * math.e))
    return math.sqrt(var_sr) * ((1 - EULER_GAMMA) * a + EULER_GAMMA * b)


def dsr(s, n_trials, trial_sharpes):
    """Deflated Sharpe for summary `s`, after `n_trials` distinct trials with these per-trade Sharpes.

    The variance of Sharpe across trials is floored at 1/T, the sampling variance of a Sharpe
    estimate under the null, so a few similar trials can't shrink the bar to nothing.
    """
    t = max(s["trades"], 2)
    var = float(np.var(trial_sharpes, ddof=1)) if len(trial_sharpes) > 1 else 0.0
    var = max(var, 1.0 / t)
    sr0 = expected_max_sharpe(max(n_trials, 1), var)
    return psr(s["sharpe"], sr0, s["trades"], s["skew"], s["kurt"]), sr0


def fold_means(trades, start, end, k):
    """Mean net return of trades in each of k equal time folds of [start, end) (walk-forward view)."""
    start, end = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    edges = [start + (end - start) * i / k for i in range(k + 1)]
    out = []
    for a, b in zip(edges, edges[1:]):
        r = [t.net_ret for t in trades if a <= pd.Timestamp(t.entry_time) < b]
        out.append({"start": a.date().isoformat(), "trades": len(r), "mean": float(np.mean(r)) if r else 0.0})
    return out


def random_p(strategy_mean, baseline_means):
    """One-sided p-value: how often random entries did at least as well."""
    b = np.asarray(baseline_means, float)
    return float((1 + (b >= strategy_mean).sum()) / (1 + len(b)))
