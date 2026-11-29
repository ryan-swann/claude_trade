"""Gate for the daily reviewer's crypto setting changes: a change must not do worse out of sample.

The reviewer tunes `params.json` after reading the last few days of trades. Those days are what it
"trained" on, so the gate tests on the year before them: [today - 395 days, today - 30 days). The new
settings pass if their replayed P/L after base costs is at least the old settings' P/L there. Doing
nothing is always allowed, so the gate can only ever keep or undo a change, never make one.

    python -m backtest gate --base git:HEAD~1 --new params.json      # exit 1 = reject
    python -m backtest.gate revert --base git:HEAD~1 --new params.json   # put the old crypto_* values back
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from agent import crypto

from . import data, metrics, research

ROOT = Path(__file__).resolve().parent.parent
TRAIN_GAP_DAYS = 30
WINDOW_DAYS = 365


def read_params(spec):
    """A params.json path, or git:<rev> for the committed version at that revision."""
    if spec.startswith("git:"):
        out = subprocess.run(["git", "show", f"{spec[4:]}:params.json"], cwd=ROOT, capture_output=True, text=True)
        if out.returncode:
            raise SystemExit(f"cannot read params.json at {spec[4:]}: {out.stderr.strip()}")
        return json.loads(out.stdout)
    return json.loads(Path(spec).read_text())


def crypto_diff(a, b):
    ca, cb = crypto.crypto_params(a), crypto.crypto_params(b)
    return {k: (ca[k], cb[k]) for k in ca if ca[k] != cb[k]}


def window(now=None):
    now = now or datetime.now(timezone.utc)
    end = (now - timedelta(days=TRAIN_GAP_DAYS)).date()
    return (end - timedelta(days=WINDOW_DAYS)).isoformat(), end.isoformat()


def check(base, new, start=None, end=None, fetch=True):
    """(passed, report text)."""
    pa, pb = read_params(base), read_params(new)
    diff = crypto_diff(pa, pb)
    if not diff:
        return True, "gate: no crypto setting changed"
    a, b = (start, end) if start and end else window()
    if fetch:
        data.download(crypto.crypto_params(pb)["crypto_symbols"], start=a, workers=4)
    _, ma = research.live(a, b, crypto.crypto_params(pa), "base", draws=0)
    _, mb = research.live(a, b, crypto.crypto_params(pb), "base", draws=0)
    ok = mb["total_pct"] >= ma["total_pct"]
    lines = [f"gate: crypto settings changed: " + ", ".join(f"{k} {x} -> {y}" for k, (x, y) in diff.items()),
             f"  test window {a} to {b} (the reviewer's last {TRAIN_GAP_DAYS} days are left out)",
             f"  old: {metrics.fmt(ma)}", f"  new: {metrics.fmt(mb)}",
             f"  {'PASS' if ok else 'FAIL'}: new P/L {mb['total_pct']:+.2%} vs old {ma['total_pct']:+.2%} of equity"]
    return ok, "\n".join(lines)


def revert(base, new):
    """Write `new` with every crypto_* key put back to its value in `base`. Returns the keys restored."""
    pa, pb = read_params(base), read_params(new)
    keys = [k for k in set(pa) | set(pb) if k.startswith("crypto_") and pa.get(k) != pb.get(k)]
    for k in keys:
        if k in pa:
            pb[k] = pa[k]
        else:
            pb.pop(k, None)
    Path(new).write_text(json.dumps(pb, indent=2) + "\n")
    return sorted(keys)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(prog="python -m backtest.gate")
    ap.add_argument("cmd", choices=["check", "revert"])
    ap.add_argument("--base", required=True)
    ap.add_argument("--new", default="params.json")
    a = ap.parse_args()
    if a.cmd == "check":
        ok, rep = check(a.base, a.new)
        print(rep)
        sys.exit(0 if ok else 1)
    print("restored:", revert(a.base, a.new))
