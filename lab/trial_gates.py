"""Rules for the trial lane (see trial_limits.py). Pure functions: metrics in, (passed, reasons) out."""
from . import gates
from . import limits as L
from . import trial_limits as T


def trial_screen(m):
    """Is a research-window backtest good enough to earn a small paper trial?"""
    pos = sum(1 for f in m["folds"] if f["trades"] and f["mean"] > 0)
    return gates._check([
        (m["lookahead_mismatches"] == 0, f"signals change when future bars are removed ({m['lookahead_mismatches']} probes): lookahead"),
        (m["trades"] >= T.TRIAL_MIN_TRADES, f"{m['trades']} trades < {T.TRIAL_MIN_TRADES}"),
        (m["mean"] >= T.TRIAL_MIN_MEAN, f"mean net trade {m['mean']:+.3%} after costs < {T.TRIAL_MIN_MEAN:+.2%}"),
        (pos >= T.TRIAL_MIN_FOLDS_POSITIVE, f"only {pos}/{len(m['folds'])} walk-forward folds positive (need {T.TRIAL_MIN_FOLDS_POSITIVE})"),
        (m["random_p"] <= T.TRIAL_MAX_RANDOM_P, f"random-entry p={m['random_p']:.3f} > {T.TRIAL_MAX_RANDOM_P}"),
    ])


def trial_graduates(fills, days, match):
    """Real fills pass the human-owned holdout gate (limits.py), after the minimum trial time.

    fills: summary of real trial fills plus psr and random_p.
    """
    ok, reasons = gates.holdout_gate(fills)
    reasons = [r.replace("holdout", "trial fills") for r in reasons]
    if days < T.TRIAL_MIN_DAYS:
        reasons.append(f"{days} days in trial < {T.TRIAL_MIN_DAYS}")
    if match is not None and match < L.MIN_SIGNAL_MATCH:
        reasons.append(f"live vs replay signal match {match} < {L.MIN_SIGNAL_MATCH}")
    return not reasons, reasons


def trial_retire(fills, loss_pct, days, research, match):
    """Reasons to end a trial now, from real fills (empty list = keep trading it).

    loss_pct: the strategy's total trial P/L as a fraction of equity (negative = loss).
    """
    out = []
    if loss_pct <= -T.TRIAL_MAX_LOSS_PCT:
        out.append(f"trial fills lost {-loss_pct:.2%} of equity (limit {T.TRIAL_MAX_LOSS_PCT:.2%})")
    if fills["trades"] >= T.TRIAL_EARLY_TRADES and fills["mean"] < 0 and fills["psr"] < T.TRIAL_EARLY_MAX_PSR:
        out.append(f"losing after {fills['trades']} fills: mean {fills['mean']:+.3%}, PSR {fills['psr']:.2f}")
    if fills["trades"] >= 10 and research.get("max_dd", 0) > 0 and fills["max_dd"] > L.RETIRE_DD_MULT * research["max_dd"]:
        out.append(f"trial drawdown {fills['max_dd']:.1%} > {L.RETIRE_DD_MULT}x backtest {research['max_dd']:.1%}")
    if match is not None and match < L.MIN_SIGNAL_MATCH - 0.10:
        out.append(f"live signals don't match replay ({match:.0%}): lookahead or nondeterminism")
    if days >= T.TRIAL_DEAD_DAYS and fills["trades"] < T.TRIAL_DEAD_TRADES:
        out.append(f"only {fills['trades']} fills in {days} days: too few signals to judge")
    if days >= T.TRIAL_MAX_DAYS:
        out.append(f"did not graduate within {T.TRIAL_MAX_DAYS} days")
    return out
