"""Promotion and retirement rules. Pure functions: metrics in, (passed, reasons) out.

These replace a human's OK, so each one is deliberately strict and every number lives in limits.py.
"""
from . import limits as L


def _check(conds):
    reasons = [msg for ok, msg in conds if not ok]
    return not reasons, reasons


def research_gate(m):
    """In-sample (research window) gate. m: summary + folds + random_p + dsr."""
    pos = sum(1 for f in m["folds"] if f["trades"] and f["mean"] > 0)
    return _check([
        (m["lookahead_mismatches"] == 0, f"signals change when future bars are removed ({m['lookahead_mismatches']} probes): lookahead"),
        (m["trades"] >= L.MIN_RESEARCH_TRADES, f"{m['trades']} trades < {L.MIN_RESEARCH_TRADES}"),
        (m["mean"] > 0, f"mean net trade {m['mean']:+.3%} is not positive after costs"),
        (pos >= L.MIN_FOLDS_POSITIVE, f"only {pos}/{len(m['folds'])} walk-forward folds positive (need {L.MIN_FOLDS_POSITIVE})"),
        (m["random_p"] <= L.MAX_RANDOM_P, f"random-entry p={m['random_p']:.3f} > {L.MAX_RANDOM_P}"),
        (m["dsr"] >= L.MIN_DSR, f"deflated Sharpe {m['dsr']:.2f} < {L.MIN_DSR} after {m['n_trials']} trials"),
    ])


def holdout_gate(m):
    return _check([
        (m["trades"] >= L.MIN_HOLDOUT_TRADES, f"holdout {m['trades']} trades < {L.MIN_HOLDOUT_TRADES}"),
        (m["mean"] > 0, f"holdout mean net trade {m['mean']:+.3%} not positive"),
        (m["psr"] >= L.MIN_HOLDOUT_PSR, f"holdout PSR {m['psr']:.2f} < {L.MIN_HOLDOUT_PSR}"),
        (m["random_p"] <= L.MAX_HOLDOUT_RANDOM_P, f"holdout random-entry p={m['random_p']:.3f} > {L.MAX_HOLDOUT_RANDOM_P}"),
    ])


def consistent_with_research(fwd, research):
    """Forward mean shouldn't sit more than 2 standard errors below the research mean."""
    if fwd["trades"] < 2:
        return False
    se = fwd["std"] / fwd["trades"] ** 0.5
    return fwd["mean"] >= research["mean"] - 2 * se


def shadow_to_paper(fwd, research, days, match):
    return _check([
        (days >= L.SHADOW_MIN_DAYS, f"{days} days in shadow < {L.SHADOW_MIN_DAYS}"),
        (fwd["trades"] >= L.SHADOW_MIN_TRADES, f"{fwd['trades']} forward trades < {L.SHADOW_MIN_TRADES}"),
        (fwd["mean"] > 0, f"forward mean {fwd['mean']:+.3%} not positive"),
        (match is None or match >= L.MIN_SIGNAL_MATCH, f"live vs replay signal match {match} < {L.MIN_SIGNAL_MATCH}"),
        (consistent_with_research(fwd, research), "forward results more than 2 SE below the backtest"),
    ])


def paper_to_promoted(fwd, days, psr):
    return _check([
        (days >= L.PAPER_MIN_DAYS, f"{days} days in paper < {L.PAPER_MIN_DAYS}"),
        (fwd["trades"] >= L.PAPER_MIN_TRADES, f"{fwd['trades']} paper-stage trades < {L.PAPER_MIN_TRADES}"),
        (psr >= L.PAPER_MIN_PSR, f"paper PSR {psr:.2f} < {L.PAPER_MIN_PSR}"),
    ])


def retire(stage, fwd, recent, recent_psr, research, days_in_stage, match):
    """Reasons to retire a live-stage strategy now (empty list = keep)."""
    out = []
    if recent["trades"] >= L.RETIRE_WINDOW and recent["mean"] < 0 and recent_psr < L.RETIRE_MAX_PSR:
        out.append(f"edge decayed: last {recent['trades']} trades mean {recent['mean']:+.3%}, PSR {recent_psr:.2f}")
    if fwd["trades"] >= 10 and research["max_dd"] > 0 and fwd["max_dd"] > L.RETIRE_DD_MULT * research["max_dd"]:
        out.append(f"forward drawdown {fwd['max_dd']:.1%} > {L.RETIRE_DD_MULT}x backtest {research['max_dd']:.1%}")
    if match is not None and match < L.MIN_SIGNAL_MATCH - 0.10:
        out.append(f"live signals don't match replay ({match:.0%}): lookahead or nondeterminism")
    if stage == "shadow" and days_in_stage > L.SHADOW_MAX_DAYS:
        out.append(f"still not promotable after {days_in_stage} days in shadow")
    return out
