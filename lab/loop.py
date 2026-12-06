"""Orchestration of the strategy lab: trials, submission, gates, stages, shadow signals, reports.

Stages: submitted -> shadow -> paper -> promoted (the strict route, research gate + holdout), or
submitted -> trial -> paper -> promoted (the trial lane: a basic screen, then small real paper orders
whose fills must pass the holdout thresholds). rejected / retired are the exits. A strategy's stage is
never stored directly; it is replayed from `stage` events in the research log (lablog/research.jsonl).
"""
import hashlib
import json
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from . import data, engine, gates, plugin, stats, trial_gates
from . import limits as L
from . import trial_limits as T
from .ledger import LOG_DIR, ROOT, Ledger, now_iso, signal_ledger

LIVE_STAGES = ("shadow", "trial", "paper", "promoted")
STAGE_CAP = {**L.STAGE_CAP_PCT, "trial": T.TRIAL_CAP_PCT}
STAGE_MAX = {**L.MAX_IN_STAGE, "trial": T.MAX_IN_TRIAL}
ALLOC_FILE = LOG_DIR / "allocations.json"
SHADOW_STATE = ROOT / "runs" / "lab-shadow-state.json"
BRIEF_FILE = ROOT / "runs" / "lab-brief.md"


def _now(now=None):
    return now or datetime.now(timezone.utc)


def _day(ts):
    return str(ts)[:10]


def limits_hash():
    return hashlib.sha256((Path(L.__file__)).read_bytes()).hexdigest()[:16]


def lab_commit():
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True,
                              text=True, timeout=10).stdout.strip() or None
    except Exception:
        return None


def seed_for(h):
    return int(h[:8], 16)


# ---- state replayed from the log

def state(ledger):
    out = {}
    for r in ledger.rows():
        if r["event"] == "submit":
            out[r["strategy"]] = {"stage": "submitted", "hash": r["hash"], "since": r["ts"], "submitted": r["ts"],
                                  "asset": r.get("asset", "crypto"),
                                  "hypothesis": r.get("hypothesis"), "source": r.get("source"), "history": []}
        elif r["event"] == "stage" and r["strategy"] in out:
            s = out[r["strategy"]]
            s["history"].append({"ts": r["ts"], "from": r["from"], "to": r["to"], "reasons": r.get("reasons", [])})
            s["stage"], s["since"] = r["to"], r["ts"]
            if r["to"] in ("shadow", "trial"):
                s["shadow_since"] = r["ts"]
                s["research"] = r.get("research")
    return out


def trials(ledger):
    """{hash: latest research-window summary} for every distinct strategy version ever backtested."""
    out = {}
    for r in ledger.rows():
        if r["event"] == "trial":
            out[r["hash"]] = r
    return out


def count_today(ledger, event, now=None, **match):
    d = _now(now).strftime("%Y-%m-%d")
    return sum(1 for r in ledger.rows() if r["event"] == event and _day(r["ts"]) == d
               and all(r.get(k) == v for k, v in match.items()))


# ---- running a strategy

def bars_for(s, end):
    return data.load(s.symbols, s.timeframe, end=end, asset=getattr(s, "asset", "crypto"))


def window_metrics(s, h, bars, start, end, draws=L.RANDOM_DRAWS):
    trades = engine.run(s, bars, start, end)
    m = stats.summary([t.net_ret for t in trades])
    base = engine.random_baseline(s, bars, start, end, trades, draws, seed_for(h)) if trades else []
    m["random_mean"] = float(sum(base) / len(base)) if len(base) else 0.0
    m["random_p"] = stats.random_p(m["mean"], base) if trades else 1.0
    m["data"] = data.fingerprint(bars, start, end)
    return m, trades


def research_metrics(s, h, ledger, bars=None):
    """Research-window backtest: walk-forward folds, random baseline, lookahead probe, deflated Sharpe."""
    start, end = L.RESEARCH_START, L.HOLDOUT_START
    bars = bars if bars is not None else bars_for(s, end)
    m, trades = window_metrics(s, h, bars, start, end)
    m["folds"] = stats.fold_means(trades, start, end, L.WF_FOLDS)
    biggest = max(bars.values(), key=len) if bars else pd.DataFrame()
    m["lookahead_mismatches"] = engine.lookahead_probe(s, biggest, L.LOOKAHEAD_PROBES, seed_for(h)) if len(biggest) else 0
    seen = trials(ledger)
    n = len(seen) + (0 if h in seen else 1)
    sharpes = [r["sharpe"] for k, r in seen.items() if k != h] + [m["sharpe"]]
    m["dsr"], m["sr_bar"] = stats.dsr(m, n, sharpes)
    m["n_trials"] = n
    return m


ATTEMPTS_DIR = LOG_DIR / "attempts"


def archive(name, h):
    """Keep the exact code of every trial (lablog/attempts/<hash>.py) so any result can be re-run."""
    ATTEMPTS_DIR.mkdir(parents=True, exist_ok=True)
    dst = ATTEMPTS_DIR / f"{h}.py"
    if not dst.exists():
        dst.write_text(plugin.path_for(name).read_text())


def discard_unsubmitted(ledger, now=None):
    """End of night: delete strategy files not waiting or live (autoresearch's "discard").

    Unsubmitted, rejected and retired code stays in lablog/attempts/ and every trial stays counted.
    Two kinds of unsubmitted file are kept for the next run instead: one whose current version has never
    been backtested (e.g. the day's backtest budget ran out before the batch reached it) unless it crashed
    today, and one that passed the trial screen but missed the day's submission quota.
    """
    keep = {k for k, v in state(ledger).items() if v["stage"] in ("submitted",) + LIVE_STAGES}
    tr = trials(ledger)
    d = _now(now).strftime("%Y-%m-%d")
    crashed = {r["strategy"] for r in ledger.rows() if r["event"] == "crash" and _day(r["ts"]) == d}
    gone = []
    for p in sorted(plugin.STRATEGY_DIR.glob("*.py")):
        if p.stem == "__init__" or p.stem in keep:
            continue
        try:
            _, h = plugin.load(p.stem)
        except plugin.PluginError:
            h = None
        t = tr.get(h) if h else None
        untested = h is not None and t is None and p.stem not in crashed
        queued = t is not None and trial_gates.trial_screen(t)[0]
        if untested or queued:
            continue
        p.unlink()
        gone.append(p.stem)
    return gone


def _log_trial(ledger, name, h, m, by, note="", s=None):
    keep = {k: m[k] for k in ("trades", "mean", "std", "sharpe", "win_rate", "max_dd", "random_mean", "random_p",
                              "dsr", "sr_bar", "n_trials", "lookahead_mismatches", "folds", "data")}
    extra = {"asset": s.asset, "side": s.side, "timeframe": s.timeframe} if s is not None else {}
    return ledger.append("trial", strategy=name, hash=h, by=by, note=note[:200], limits=limits_hash(),
                         commit=lab_commit(), **keep, **extra)


def backtest(name, ledger=None, now=None, by="agent", bars=None, note=""):
    """What the proposing agent runs while iterating. Research window only; every new version is a trial."""
    ledger = ledger or Ledger()
    used = count_today(ledger, "trial", now) + count_today(ledger, "crash", now)
    if used >= L.MAX_BACKTESTS_PER_NIGHT:
        return {"ok": False, "error": f"nightly backtest budget used ({used}/{L.MAX_BACKTESTS_PER_NIGHT})"}
    try:
        s, h = plugin.load(name)
        m = research_metrics(s, h, ledger, bars)
    except Exception as e:  # a crash is logged (like autoresearch's "crash" rows) but is not a counted trial
        ledger.append("crash", strategy=name, by=by, note=note[:200], error=f"{type(e).__name__}: {e}"[:300])
        return {"ok": False, "error": f"{type(e).__name__}: {e}"}
    _log_trial(ledger, name, h, m, by, note, s)
    archive(name, h)
    passed, reasons = gates.research_gate(m)
    return {"ok": True, "strategy": name, "hash": h, "research_gate": "pass" if passed else "fail",
            "reasons": reasons, "metrics": {k: m[k] for k in ("trades", "mean", "sharpe", "win_rate", "max_dd",
                                                              "random_mean", "random_p", "dsr", "sr_bar", "n_trials", "folds")},
            "backtests_left_tonight": L.MAX_BACKTESTS_PER_NIGHT - used - 1}


def submit(name, ledger=None, now=None, by="agent"):
    """Log a submission, then park the file: it is archived by hash in lablog/attempts/ and restored by
    `evaluate` after the loop guard runs. (Leaving it in lab/strategies/ made the guard revert the just-
    submitted file as an out-of-scope edit, which is how the only passing idea was lost on 2026-11-29.)
    """
    ledger = ledger or Ledger()
    if count_today(ledger, "submit", now) >= L.MAX_NEW_PER_NIGHT:
        return {"ok": False, "error": f"already submitted {L.MAX_NEW_PER_NIGHT} strategies tonight"}
    try:
        s, h = plugin.load(name)
    except plugin.PluginError as e:
        return {"ok": False, "error": str(e)}
    for r in ledger.rows():
        if r["event"] == "submit" and r["strategy"] == name:
            return {"ok": False, "error": f"name {name} was already submitted on {r['ts'][:10]}; names are single use"}
        if r["event"] == "submit" and r["hash"] == h:
            return {"ok": False, "error": f"identical code was already submitted as {r['strategy']}"}
    if h not in trials(ledger):
        return {"ok": False, "error": "backtest this exact version first (python -m lab backtest NAME)"}
    archive(name, h)
    ledger.append("submit", strategy=name, hash=h, hypothesis=s.hypothesis, source=s.source,
                  timeframe=s.timeframe, symbols=list(s.symbols), by=by, asset=s.asset, side=s.side)
    if by == "agent":
        plugin.path_for(name).unlink()
    return {"ok": True, "strategy": name, "hash": h,
            "note": "parked: the evaluator restores it from the archive and gates it after tonight's run"}


def restore(name, h):
    """Put a parked (or reverted) submitted file back from its archived code, if the hash matches."""
    p, src = plugin.path_for(name), ATTEMPTS_DIR / f"{h}.py"
    if p.exists() or not src.exists():
        return False
    text = src.read_text()
    if plugin.source_hash(text) != h:
        return False
    p.write_text(text)
    return True


def auto_submit(ledger, now=None, by="evaluator"):
    """Code's backstop against a do-nothing night, and the batch runner for the idea backlog.

    Every strategy file still waiting in lab/strategies/ (unsubmitted) is backtested if it hasn't been,
    and the best ones that pass the trial screen are submitted up to tonight's quota, ranked by
    deflated Sharpe then mean. Returns [(name, outcome)].
    """
    st = state(ledger)
    out, ok = [], []
    for p in sorted(plugin.STRATEGY_DIR.glob("*.py")):
        name = p.stem
        if name == "__init__" or name in st:
            continue
        try:
            _, h = plugin.load(name)
        except plugin.PluginError as e:
            out.append((name, f"skipped: {e}"))
            continue
        t = trials(ledger).get(h)
        if t is None:
            r = backtest(name, ledger, now, by=by, note=f"auto: backtested by the {by}")
            if not r["ok"]:
                out.append((name, f"skipped: {r['error']}"))
                continue
            t = trials(ledger)[h]
        passed, reasons = trial_gates.trial_screen(t)
        if passed:
            ok.append((t["dsr"], t["mean"], name))
        else:
            out.append((name, "not submitted: " + "; ".join(reasons)[:160]))
    left = L.MAX_NEW_PER_NIGHT - count_today(ledger, "submit", now)
    for _, _, name in sorted(ok, reverse=True):
        if left <= 0:
            out.append((name, "not submitted: nightly submission quota used"))
            continue
        r = submit(name, ledger, now, by=by)
        out.append((name, "auto-submitted" if r["ok"] else f"not submitted: {r['error']}"))
        left -= r["ok"]
    return out


def _stage(ledger, name, h, frm, to, reasons=(), **extra):
    return ledger.append("stage", strategy=name, hash=h, **{"from": frm, "to": to}, reasons=list(reasons), **extra)


def holdout_used(ledger, name, h):
    return any(r["event"] == "holdout" and (r["strategy"] == name or r["hash"] == h) for r in ledger.rows())


def evaluate_submitted(ledger, now=None, loader=None):
    """Gate tonight's submissions. Returns a list of (name, outcome) for the report."""
    loader = loader or (lambda s: bars_for(s, L.HOLDOUT_END))
    out = []
    st = state(ledger)
    tr = trials(ledger)
    for name, s0 in st.items():
        if s0["stage"] != "submitted":
            continue
        t0 = tr.get(s0["hash"])
        if t0 is not None and not gates.research_gate(t0)[0] and trial_gates.trial_screen(t0)[0] \
                and sum(1 for v in state(ledger).values() if v["stage"] == "trial" and v["asset"] == s0["asset"]) >= T.MAX_IN_TRIAL \
                and not evict_for(ledger, name, now, s0["asset"]):
            out.append((name, "waiting: trial lane full"))   # cheap: no re-run while it can only wait
            continue
        restore(name, s0["hash"])
        try:
            s, h = plugin.load(name)
        except plugin.PluginError as e:
            _stage(ledger, name, s0["hash"], "submitted", "rejected", [str(e)])
            out.append((name, "rejected"))
            continue
        if h != s0["hash"]:
            _stage(ledger, name, s0["hash"], "submitted", "rejected", ["file changed after submission"])
            out.append((name, "rejected"))
            continue
        bars = loader(s)
        m = research_metrics(s, h, ledger, {k: v[v.index < pd.Timestamp(L.HOLDOUT_START, tz="UTC")] for k, v in bars.items()})
        if h not in trials(ledger):
            _log_trial(ledger, name, h, m, "evaluator", s=s)
        passed, reasons = gates.research_gate(m)
        if not passed:
            tpass, treasons = trial_gates.trial_screen(m)
            if not tpass:
                _stage(ledger, name, h, "submitted", "rejected", reasons + ["trial screen: " + r for r in treasons],
                       research=_slim(m))
                out.append((name, "rejected"))
                continue
            if sum(1 for v in state(ledger).values() if v["stage"] == "trial" and v["asset"] == s.asset) >= T.MAX_IN_TRIAL \
                    and not evict_for(ledger, name, now, s.asset):
                out.append((name, "waiting: trial lane full"))
                continue
            _stage(ledger, name, h, "submitted", "trial", ["failed the strict research gate, passed the trial screen: "
                                                           + "; ".join(reasons)], research=_slim(m))
            out.append((name, "trial"))
            continue
        live = state(ledger)
        if sum(1 for v in live.values() if v["stage"] == "shadow") >= L.MAX_IN_STAGE["shadow"]:
            out.append((name, "waiting: shadow stage full"))
            continue
        if count_today(ledger, "holdout", now) >= L.MAX_HOLDOUT_PER_NIGHT:
            out.append((name, "waiting: holdout budget for tonight used"))
            continue
        if sum(1 for r in ledger.rows() if r["event"] == "holdout") >= L.HOLDOUT_BUDGET:
            out.append((name, "waiting: holdout window spent, roll HOLDOUT_* in lab/limits.py"))
            continue
        if holdout_used(ledger, name, h):
            _stage(ledger, name, h, "submitted", "rejected", ["holdout already used for this strategy"])
            out.append((name, "rejected"))
            continue
        hm, _ = window_metrics(s, h, bars, L.HOLDOUT_START, L.HOLDOUT_END)
        hm["psr"] = stats.psr(hm["sharpe"], 0.0, hm["trades"], hm["skew"], hm["kurt"])
        hpass, hreasons = gates.holdout_gate(hm)
        ledger.append("holdout", strategy=name, hash=h, passed=hpass, metrics=_slim(hm))
        if hpass:
            _stage(ledger, name, h, "submitted", "shadow", research=_slim(m))
            out.append((name, "shadow"))
        else:
            _stage(ledger, name, h, "submitted", "rejected", hreasons, research=_slim(m))
            out.append((name, "rejected"))
    return out


def trial_fills(name, since, s=None, bars=None, rows=None, seed=0):
    """Summary of a strategy's real lab fills since `since`, plus PSR, random-entry p and total P/L."""
    from agent import lab_trader
    fl = lab_trader.fills(name, since, rows)
    rets = [float(r.get("ret") or 0) for r in fl]
    f = stats.summary(rets)
    f["psr"] = stats.psr(f["sharpe"], 0, f["trades"], f["skew"], f["kurt"])
    f["random_p"] = 1.0
    if s is not None and bars and fl:
        class _T:  # engine.random_baseline only needs each trade's symbol
            def __init__(self, sym):
                self.symbol = sym
        fake = [_T(r["symbol"]) for r in fl if r.get("symbol") in bars]
        base = engine.random_baseline(s, bars, since, max(r["time"] for r in fl), fake, L.RANDOM_DRAWS, seed) if fake else []
        f["random_p"] = stats.random_p(f["mean"], base) if len(base) else 1.0
    f["pl"] = round(sum(float(r.get("pl") or 0) for r in fl), 2)
    eq = [float(r["equity"]) for r in fl if r.get("equity")]
    f["loss_pct"] = f["pl"] / eq[-1] if eq else 0.0
    return f


def evict_for(ledger, newcomer, now=None, asset="crypto"):
    """Make room in a full trial lane: retire the worst trial with >= TRIAL_MIN_DAYS and no positive fills."""
    now = _now(now)
    worst = None
    for name, st in state(ledger).items():
        if st["stage"] != "trial" or st["asset"] != asset or _days(st["since"], now) < T.TRIAL_MIN_DAYS:
            continue
        f = trial_fills(name, st["since"])
        if f["mean"] <= 0 and (worst is None or f["mean"] < worst[0]):
            worst = (f["mean"], name, st)
    if not worst:
        return False
    _, name, st = worst
    _stage(ledger, name, st["hash"], "trial", "retired",
           [f"evicted for {newcomer}: no positive fills after {_days(st['since'], now)} days"])
    return True


def _slim(m):
    return {k: m[k] for k in ("trades", "mean", "std", "sharpe", "win_rate", "max_dd", "random_p", "dsr", "psr",
                              "data") if k in m}


def _days(since, now):
    return (now - pd.Timestamp(since).to_pydatetime()).days


def signal_match(name, s, bars, since, now):
    """Jaccard overlap of live-logged entry signals and replayed ones over the logged span (None if too few)."""
    logged = {(r["symbol"], r["bar"]) for r in signal_ledger(name).rows() if r["event"] == "signal"}
    span = [r["bar"] for r in signal_ledger(name).rows() if r["event"] in ("signal", "tick")]
    if not span:
        return None
    a, b = pd.Timestamp(min(span)), pd.Timestamp(max(span))
    replay = set()
    for sym in s.symbols:
        df = bars.get(sym)
        if df is None or df.empty:
            continue
        sig = engine.signals(s, df)
        for t in df.index[sig]:
            if a <= t <= b:
                replay.add((sym, t.isoformat()))
    union = logged | replay
    if len(union) < 10:
        return None
    return round(len(logged & replay) / len(union), 3)


def review_live(ledger, now=None, loader=None):
    """Advance or retire strategies already in shadow / paper / promoted."""
    now = _now(now)
    loader = loader or (lambda s: bars_for(s, now))
    out = []
    for name, st in state(ledger).items():
        if st["stage"] not in LIVE_STAGES:
            continue
        try:
            s, h = plugin.load(name)
        except plugin.PluginError as e:
            _stage(ledger, name, st["hash"], st["stage"], "retired", [f"no longer loads: {e}"])
            out.append((name, "retired"))
            continue
        if h != st["hash"]:
            _stage(ledger, name, st["hash"], st["stage"], "retired", ["file changed while live"])
            out.append((name, "retired"))
            continue
        bars = loader(s)
        if st["stage"] == "trial":
            out.append((name, review_trial(ledger, name, s, h, st, bars, now)))
            continue
        trades = engine.run(s, bars, st["shadow_since"], now)
        fwd = stats.summary([t.net_ret for t in trades])
        recent_r = [t.net_ret for t in trades][-L.RETIRE_WINDOW:]
        recent = stats.summary(recent_r)
        recent_psr = stats.psr(recent["sharpe"], 0, recent["trades"], recent["skew"], recent["kurt"])
        research = st.get("research") or {"mean": 0, "std": 0, "max_dd": 0}
        days = _days(st["since"], now)
        match = signal_match(name, s, bars, st["shadow_since"], now)
        fm = {**_slim(fwd), "signal_match": match, "days_in_stage": days}
        why = gates.retire(st["stage"], fwd, recent, recent_psr, research, days, match)
        if why:
            _stage(ledger, name, h, st["stage"], "retired", why, forward=fm)
            out.append((name, "retired"))
            continue
        live = state(ledger)
        count = lambda stg: sum(1 for v in live.values() if v["stage"] == stg)
        if st["stage"] == "shadow":
            ok, reasons = gates.shadow_to_paper(fwd, research, days, match)
            if ok and count("paper") < STAGE_MAX["paper"]:
                _stage(ledger, name, h, "shadow", "paper", forward=fm)
                out.append((name, "paper"))
                continue
        elif st["stage"] == "paper":
            p_trades = [t for t in trades if pd.Timestamp(t.entry_time) >= pd.Timestamp(st["since"])]
            pf = stats.summary([t.net_ret for t in p_trades])
            ok, reasons = gates.paper_to_promoted(pf, days, stats.psr(pf["sharpe"], 0, pf["trades"], pf["skew"], pf["kurt"]))
            if ok and count("promoted") < STAGE_MAX["promoted"]:
                _stage(ledger, name, h, "paper", "promoted", forward=fm)
                out.append((name, "promoted"))
                continue
        ledger.append("check", strategy=name, hash=h, stage=st["stage"], forward=fm)
        out.append((name, f"stays in {st['stage']}"))
    return out


def review_trial(ledger, name, s, h, st, bars, now):
    """Trial lane: judged on real paper fills. Retire on losses / no signals / timeout, graduate to paper."""
    days = _days(st["since"], now)
    f = trial_fills(name, st["since"], s, bars, seed=seed_for(h))
    match = signal_match(name, s, bars, st["shadow_since"], now)
    fm = {**_slim(f), "pl": f["pl"], "loss_pct": round(f["loss_pct"], 5), "random_p": f["random_p"],
          "signal_match": match, "days_in_stage": days, "basis": "real paper fills"}
    why = trial_gates.trial_retire(f, f["loss_pct"], days, st.get("research") or {}, match)
    if why:
        _stage(ledger, name, h, "trial", "retired", why, forward=fm)
        return "retired"
    ok, reasons = trial_gates.trial_graduates(f, days, match)
    if ok and sum(1 for v in state(ledger).values() if v["stage"] == "paper") < STAGE_MAX["paper"]:
        _stage(ledger, name, h, "trial", "paper", ["trial fills passed the holdout thresholds"], forward=fm)
        return "paper"
    ledger.append("check", strategy=name, hash=h, stage="trial", forward=fm, waiting_on=reasons[:4])
    return "stays in trial"


def allocations(ledger):
    """Equity fraction per trial/paper/promoted strategy, capped per stage and in total, per asset class."""
    from . import stock_limits as SL
    st = state(ledger)
    rank = {"promoted": 0, "paper": 1, "trial": 2}
    order = sorted((v["since"], k) for k, v in st.items() if v["stage"] in rank)
    order.sort(key=lambda x: (rank[st[x[1]]["stage"]], x[0]))
    out, totals = {}, {"crypto": 0.0, "stock": 0.0}
    for _, name in order:
        asset = st[name].get("asset", "crypto")
        if asset == "stock":
            cap = min(SL.STOCK_STAGE_CAP_PCT[st[name]["stage"]], SL.STOCK_LAB_TOTAL_CAP_PCT - totals["stock"])
        else:
            cap = min(STAGE_CAP[st[name]["stage"]], L.LAB_TOTAL_CAP_PCT - totals["crypto"])
        if cap <= 0:
            continue
        out[name] = {"stage": st[name]["stage"], "cap_pct": round(cap, 4), "hash": st[name]["hash"], "asset": asset}
        totals[asset] += cap
    total = totals["crypto"]
    # live_orders: agent/lab_trader.py (run by crypto-tick) places paper orders for these strategies.
    return {"updated": now_iso(), "total_cap_pct": round(total, 4), "stock_total_cap_pct": round(totals["stock"], 4),
            "live_orders": True, "strategies": out}


def write_allocations(ledger):
    a = allocations(ledger)
    ALLOC_FILE.parent.mkdir(parents=True, exist_ok=True)
    ALLOC_FILE.write_text(json.dumps(a, indent=2) + "\n")
    return a


# ---- shadow signals (no orders)

def shadow_tick(ledger=None, now=None, loader=None):
    """Log entry signals on newly closed bars for every live-stage strategy. Never trades."""
    ledger, now = ledger or Ledger(), _now(now)
    loader = loader or (lambda s: bars_for(s, now))
    try:
        seen = json.loads(SHADOW_STATE.read_text())
    except (OSError, ValueError):
        seen = {}
    logged = 0
    for name, st in state(ledger).items():
        if st["stage"] not in LIVE_STAGES:
            continue
        try:
            s, h = plugin.load(name)
        except plugin.PluginError:
            continue
        bars = loader(s)
        sl = signal_ledger(name)
        for sym in s.symbols:
            df = bars.get(sym)
            if df is None or df.empty:
                continue
            key = f"{name}|{sym}"
            last = pd.Timestamp(seen.get(key) or st["shadow_since"])
            new = df.index[df.index > last] if seen.get(key) else df.index[df.index >= last]
            for t in new[-200:]:
                if engine.signals(s, df[df.index <= t])[-1]:
                    sl.append("signal", strategy=name, hash=h, symbol=sym, bar=t.isoformat(), close=float(df.loc[t, "c"]))
                    logged += 1
            if len(new):
                seen[key] = new[-1].isoformat()
        sl.append("tick", strategy=name, bar=max((pd.Timestamp(v) for k, v in seen.items() if k.startswith(name + "|")),
                                                 default=pd.Timestamp(st["shadow_since"])).isoformat())
    SHADOW_STATE.parent.mkdir(parents=True, exist_ok=True)
    SHADOW_STATE.write_text(json.dumps(seen, indent=1))
    return logged


# ---- what the agent sees, and what Ryan sees

def brief(ledger=None, now=None):
    """runs/lab-brief.md for the proposing agent. Holdout results appear as pass/fail only."""
    ledger, now = ledger or Ledger(), _now(now)
    rows, st, tr = ledger.rows(), state(ledger), trials(ledger)
    n = len(tr)
    sharpes = [r["sharpe"] for r in tr.values()]
    _, bar = stats.dsr({"trades": L.MIN_RESEARCH_TRADES, "sharpe": 0, "skew": 0, "kurt": 3}, n + 1, sharpes)
    used = count_today(ledger, "trial", now) + count_today(ledger, "crash", now)
    out = [f"# Lab brief {now:%Y-%m-%d}", "",
           f"- Distinct strategy versions tried so far: **{n}**. Your next one has to clear a per-trade Sharpe of about "
           f"**{bar:.3f}** (at {L.MIN_RESEARCH_TRADES} trades) to pass the deflated-Sharpe gate; the bar rises with every new version.",
           f"- Budget tonight: {L.MAX_BACKTESTS_PER_NIGHT - used} backtests, "
           f"{L.MAX_NEW_PER_NIGHT - count_today(ledger, 'submit', now)} submissions.",
           f"- Research window {L.RESEARCH_START} to {L.HOLDOUT_START}. Costs {L.COST_PER_SIDE:.2%} per side.",
           f"- Trial lane: a version that misses the strict gate but has >= {T.TRIAL_MIN_TRADES} trades, a mean of at least "
           f"{T.TRIAL_MIN_MEAN:+.2%} per trade after costs, >= {T.TRIAL_MIN_FOLDS_POSITIVE}/{L.WF_FOLDS} positive folds, random-entry p <= {T.TRIAL_MAX_RANDOM_P} "
           f"and no lookahead gets real paper orders at {T.TRIAL_CAP_PCT:.1%} of equity. "
           f"{sum(1 for v in st.values() if v['stage'] == 'trial')}/{T.MAX_IN_TRIAL} trial slots in use.",
           f"- Nights in a row with nothing submitted: **{idle_nights(ledger, now)}**.", "",
           "## Strategies by stage", ""]
    for stage in ("promoted", "paper", "trial", "shadow", "submitted"):
        names = [k for k, v in st.items() if v["stage"] == stage]
        out.append(f"- {stage}: {', '.join(names) if names else 'none'}")
    live_fills = [(k, trial_fills(k, v["since"])) for k, v in st.items() if v["stage"] in ("trial", "paper", "promoted")]
    if live_fills:
        out += ["", "## Real paper fills of live lab strategies", "", "| strategy | fills | mean/trade | P/L $ |", "|---|---|---|---|"]
        out += [f"| {k} | {f['trades']} | {f['mean']:+.3%} | {f['pl']:+.2f} |" for k, f in live_fills]
    out += ["", "## Research history (newest first)", "", "| strategy | asset | outcome | trades | mean/trade | DSR | rand p | trial screen | why | idea |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    last_trial = {}
    for r in rows:
        if r["event"] == "trial":
            last_trial[r["strategy"]] = r
    names = list(dict.fromkeys([r["strategy"] for r in reversed(rows) if r["event"] in ("trial", "submit", "crash")]))
    for name in names[:60]:
        t, s = last_trial.get(name, {}), st.get(name)
        outcome = s["stage"] if s else "not submitted"
        why = "; ".join(s["history"][-1]["reasons"]) if s and s["history"] else ""
        if any(r["event"] == "holdout" and r["strategy"] == name and not r["passed"] for r in rows):
            why = "failed the holdout"   # holdout numbers are never shown to the agent
        idea = (s or {}).get("hypothesis") or t.get("note") or ""
        screen = ("pass" if trial_gates.trial_screen(t)[0] else "fail") if t else ""
        asset = f"{t.get('asset', 'crypto')} {t.get('side', 'long')}"
        out.append(f"| {name} | {asset} | {outcome} | {t.get('trades', '')} | {t.get('mean', 0):+.3%} | {t.get('dsr', 0):.2f} | "
                   f"{t.get('random_p', 1):.2f} | {screen} | {why[:120]} | {idea[:120]} |")
    BRIEF_FILE.parent.mkdir(parents=True, exist_ok=True)
    BRIEF_FILE.write_text("\n".join(out) + "\n")
    return BRIEF_FILE


def idle_nights(ledger, now=None):
    """Consecutive nights (UTC days, up to yesterday) with no submission at all. The lab's stuck-meter."""
    now = _now(now)
    days = {_day(r["ts"]) for r in ledger.rows() if r["event"] == "submit"}
    first = min((_day(r["ts"]) for r in ledger.rows()), default=None)
    n, d = 0, now.date() - timedelta(days=1)
    while first and d.isoformat() >= first and d.isoformat() not in days:
        n, d = n + 1, d - timedelta(days=1)
    return n


def results_tsv(ledger=None):
    """lablog/results.tsv: one line per experiment (autoresearch style), derived from the log."""
    ledger = ledger or Ledger()
    st = state(ledger)
    lines = ["ts\tstrategy\thash\ttrades\tmean_net\tdsr\trandom_p\tstatus\tnote"]
    for r in ledger.rows():
        if r["event"] == "trial":
            status = st.get(r["strategy"], {}).get("stage", "discard") if st.get(r["strategy"], {}).get("hash") == r["hash"] else "discard"
            lines.append(f"{r['ts']}\t{r['strategy']}\t{r['hash']}\t{r['trades']}\t{r['mean']:.5f}\t{r['dsr']:.3f}\t"
                         f"{r['random_p']:.3f}\t{status}\t{(r.get('note') or '').replace(chr(9), ' ')}")
        elif r["event"] == "crash":
            lines.append(f"{r['ts']}\t{r['strategy']}\t-\t0\t0\t0\t1\tcrash\t{r.get('error', '')[:100]}")
    p = LOG_DIR / "results.tsv"
    p.write_text("\n".join(lines) + "\n")
    return p


def recap(ledger=None, now=None, hours=24):
    """journal/<date>-lab.md + -lab.json: what was tried, what moved stage, and why. For the daily recap."""
    ledger, now = ledger or Ledger(), _now(now)
    since = now - timedelta(hours=hours)
    recent = [r for r in ledger.rows() if pd.Timestamp(r["ts"]).to_pydatetime() >= since]
    tried = [r for r in recent if r["event"] == "trial"]
    crashes = [r for r in recent if r["event"] == "crash"]
    moves = [r for r in recent if r["event"] == "stage"]
    violations = [r for r in recent if r["event"] == "violation"]
    st = state(ledger)
    holdouts = sum(1 for r in ledger.rows() if r["event"] == "holdout")
    summary = {
        "date": f"{now:%Y-%m-%d}", "trials_total": len(trials(ledger)), "tried": len(tried), "crashes": len(crashes),
        "submitted": [r["strategy"] for r in recent if r["event"] == "submit"],
        "moves": [{"strategy": r["strategy"], "from": r["from"], "to": r["to"], "reasons": r.get("reasons", [])} for r in moves],
        "roster": {stg: [k for k, v in st.items() if v["stage"] == stg] for stg in LIVE_STAGES},
        "allocations": allocations(ledger)["strategies"], "violations": [r.get("paths") for r in violations],
        "holdout_used": f"{holdouts}/{L.HOLDOUT_BUDGET}",
        "auto_submitted": [r["strategy"] for r in recent if r["event"] == "submit" and r.get("by") == "evaluator"],
        "batch_submitted": [r["strategy"] for r in recent if r["event"] == "submit" and r.get("by") == "batch"],
        "agent_runs": [{k: r.get(k) for k in ("ts", "mode", "exit", "seconds", "error")} for r in recent if r["event"] == "agent_run"],
        "waiting": [k for k, v in st.items() if v["stage"] == "submitted"],
        "idle_nights": idle_nights(ledger, now + timedelta(days=1)),
        "fills": {k: {x: f[x] for x in ("trades", "mean", "pl")} for k, f in
                  ((k, trial_fills(k, v["since"])) for k, v in st.items() if v["stage"] in ("trial", "paper", "promoted"))},
    }
    md = [f"# Strategy lab {summary['date']}", "",
          f"Tried {len(tried)} strategy versions ({len(crashes)} crashed), {summary['trials_total']} distinct versions all time. "
          f"Holdout used {summary['holdout_used']}.", ""]
    for m in summary["moves"]:
        md.append(f"- **{m['strategy']}**: {m['from']} -> {m['to']}" + (f" ({'; '.join(m['reasons'])[:200]})" if m["reasons"] else ""))
    if not summary["moves"]:
        md.append("- No stage changes.")
    md += ["", "Live roster: " + ", ".join(f"{k}: {', '.join(v) or 'none'}" for k, v in summary["roster"].items())]
    if summary["auto_submitted"]:
        md.append(f"\nThe evaluator auto-submitted {', '.join(summary['auto_submitted'])} (the agent left them unsubmitted).")
    if summary["batch_submitted"]:
        md.append(f"\nThe backlog batch submitted {', '.join(summary['batch_submitted'])}.")
    if summary["waiting"]:
        md.append(f"\nWaiting for a trial slot: {', '.join(summary['waiting'])}.")
    runs = summary["agent_runs"]
    bad = [r for r in runs if not agent_run_ok(r)]
    if bad:
        last = bad[-1]
        md.append(f"\nWARNING: the research agent failed {len(bad)} of {len(runs)} runs (last: exit {last['exit']} after "
                  f"{last['seconds']}s: {(last.get('error') or '')[:160]}). If every run ends within seconds, Claude Code on "
                  "goku is probably signed out: run `claude` there and type `/login`. The backlog batch still runs without it.")
    if summary["fills"]:
        md += ["", "Real paper fills since each strategy went live (net of fees):"]
        md += [f"- {k}: {f['trades']} fills, mean {f['mean']:+.2%}/trade, P/L ${f['pl']:+.2f}" for k, f in summary["fills"].items()]
    if summary["idle_nights"] >= 2:
        md.append(f"\nWARNING: STUCK. {summary['idle_nights']} nights in a row with nothing submitted to the gates. "
                  "Check logs/lab.log for the agent run and the brief for what it saw.")
    if not any(summary["roster"].values()):
        md.append("\nWARNING: no lab strategy is live (shadow, trial, paper or promoted), so the lab is not testing anything.")
    if violations:
        md.append(f"\nWARNING: the research agent tried to edit files outside lab/strategies/: {summary['violations']} (reverted).")
    if holdouts >= L.HOLDOUT_BUDGET:
        md.append("\nWARNING: the holdout window is spent; roll HOLDOUT_START/HOLDOUT_END forward in lab/limits.py.")
    j = ROOT / "journal"
    j.mkdir(exist_ok=True)
    (j / f"{summary['date']}-lab.md").write_text("\n".join(md) + "\n")
    (j / f"{summary['date']}-lab.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


# ---- the research agent's own runs (logged by scripts/goku_lab.sh, so a signed-out or crashing agent shows up)

AGENT_MIN_SECONDS = 60   # a real run reads the brief and backtests; one that ends sooner did nothing


def agent_run_ok(r):
    return r.get("exit") == 0 and (r.get("seconds") or 0) >= AGENT_MIN_SECONDS


def log_agent_run(ledger, mode, exit_code, seconds, error=""):
    r = {"mode": mode, "exit": int(exit_code), "seconds": int(seconds), "error": (error or "")[:200]}
    ledger.append("agent_run", **r)
    return {**r, "ok": agent_run_ok(r)}
