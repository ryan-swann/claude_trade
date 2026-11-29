"""python -m backtest <command>

  download            fill the 1-minute bar cache (no keys needed)          -> python -m backtest.data download
  live                replay the live crypto sleeve with real costs, per cost scenario
  candidates          walk-forward + random baseline + one-time holdout for every candidate family
  gate                compare params.json crypto settings against a base version, out of sample
  report              write the Markdown report from saved results

Results land in $BACKTEST_OUT (default: backtest/results/, gitignored) with a run record each.
"""
import argparse
import json
import os
import sys
from pathlib import Path

from agent import crypto

from . import metrics, research


def out_dir():
    return Path(os.environ.get("BACKTEST_OUT") or Path(__file__).resolve().parent / "results")


def cmd_live(a):
    C = crypto.crypto_params(json.loads(Path(a.params).read_text()) if a.params else crypto.DEFAULTS)
    res = {"record": research.run_record("live", {"start": a.start, "end": a.end, "params": C}), "runs": {}}
    for costs in a.costs.split(","):
        trades, m = research.live(a.start, a.end, C, costs, draws=a.draws)
        print(f"[{costs}] {metrics.fmt(m)}", flush=True)
        res["runs"][costs] = {"metrics": m, "trades": [t.to_dict() for t in trades] if a.trades else None}
    p = research.save(res, a.out or out_dir() / f"live-{a.start}-{a.end}.json")
    print(f"saved {p}")
    return res


def cmd_candidates(a):
    names = a.names.split(",") if a.names else list(research.GRIDS)
    res = {"record": research.run_record("candidates", {"names": names, "costs": a.costs,
                                                         "max_spread": a.max_spread}), "results": {}}
    for n in names:
        look = research.lookahead_check(n)
        for costs in a.costs.split(","):
            r = research.evaluate(n, costs, a.max_spread, draws=a.draws, holdout=not a.no_holdout)
            r["lookahead_mismatches"] = look
            res["results"][f"{n}/{costs}"] = r
            o = r["oos"]
            h = r.get("holdout")
            print(f"[{n} / {costs}] walk-forward: {metrics.fmt(o)}" +
                  (f"\n    holdout: {metrics.fmt(h)}" if h else "") + f"\n    lookahead probes failing: {look}",
                  flush=True)
    p = research.save(res, a.out or out_dir() / "candidates.json")
    print(f"saved {p}")
    return res


def cmd_gate(a):
    from . import gate
    ok, report = gate.check(a.base, a.new, start=a.start, end=a.end)
    print(report)
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m backtest")
    sub = ap.add_subparsers(dest="cmd", required=True)
    lv = sub.add_parser("live")
    lv.add_argument("--start", default=research.RESEARCH_START)
    lv.add_argument("--end", default=research.HOLDOUT_START)
    lv.add_argument("--costs", default="low,base,high")
    lv.add_argument("--params", default=None, help="params.json to read crypto_* settings from (default: code defaults)")
    lv.add_argument("--draws", type=int, default=100)
    lv.add_argument("--trades", action="store_true", help="include every trade in the output")
    lv.add_argument("--out", default=None)
    cd = sub.add_parser("candidates")
    cd.add_argument("--names", default=None)
    cd.add_argument("--costs", default="base")
    cd.add_argument("--max-spread", type=float, default=None)
    cd.add_argument("--draws", type=int, default=200)
    cd.add_argument("--no-holdout", action="store_true")
    cd.add_argument("--out", default=None)
    g = sub.add_parser("gate")
    g.add_argument("--base", required=True, help="params.json before the change (a path or git:<rev>)")
    g.add_argument("--new", default="params.json")
    g.add_argument("--start", default=None)
    g.add_argument("--end", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "live":
        cmd_live(a)
    elif a.cmd == "candidates":
        cmd_candidates(a)
    elif a.cmd == "gate":
        return cmd_gate(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
