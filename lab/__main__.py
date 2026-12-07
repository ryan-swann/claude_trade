"""python -m lab <command>. Only `backtest` and `submit` are for the research agent; the rest run from cron.

The lab never places orders: it has no trading code path, only read-only market data (`fetch`).
"""
import argparse
import json
import sys

p = argparse.ArgumentParser(prog="python -m lab")
sub = p.add_subparsers(dest="cmd", required=True)
b = sub.add_parser("backtest", help="research-window backtest of lab/strategies/NAME.py (counts as a trial)")
b.add_argument("name")
b.add_argument("--note", default="", help="one line: what this version tries")
s = sub.add_parser("submit", help="submit a backtested strategy to the gates (names are single use)")
s.add_argument("name")
sub.add_parser("brief", help="write runs/lab-brief.md for the research agent")
sub.add_parser("batch", help="backtest every untested file in lab/strategies/ and submit all that pass the trial screen")
ar = sub.add_parser("agent-status", help="log how the research agent's run ended (from scripts/goku_lab.sh)")
ar.add_argument("--mode", required=True)
ar.add_argument("--exit", type=int, required=True)
ar.add_argument("--seconds", type=int, required=True)
ar.add_argument("--error", default="")
e = sub.add_parser("evaluate", help="gate submissions, advance or retire live-stage strategies")
e.add_argument("--quick", action="store_true", help="hourly: gate submissions only, no reviews of live strategies")
sub.add_parser("shadow-tick", help="log entry signals for live-stage strategies (no orders)")
sub.add_parser("fetch", help="extend the local bar cache from Alpaca market data")
sub.add_parser("recap", help="write journal/<date>-lab.md for the daily recap")
g = sub.add_parser("guard", help="check protected limits, logs, and (with --loop) the agent's edit scope")
g.add_argument("--loop", action="store_true", help="revert agent edits outside lab/strategies/")
g.add_argument("--base", help="git ref: logs must only have been appended to since, and limits must match its pin")
sub.add_parser("lock", help="re-pin protected values (humans only, in a reviewed PR)")
a = p.parse_args()


def show(x):
    print(json.dumps(x, indent=1, default=str))


if a.cmd == "backtest":
    from .loop import backtest
    r = backtest(a.name, note=a.note)
    show(r)
    sys.exit(0 if r["ok"] else 1)
elif a.cmd == "submit":
    from .loop import submit
    r = submit(a.name)
    show(r)
    sys.exit(0 if r["ok"] else 1)
elif a.cmd == "brief":
    from .loop import brief
    print(brief())
elif a.cmd == "batch":
    # Plain code, no model calls: the idea backlog (docs/strategy-ideas.md) lives as files in lab/strategies/.
    from .guard import check_protected
    from .ledger import Ledger
    from .loop import auto_submit, results_tsv
    if check_protected():
        show({"refused": check_protected()})
        sys.exit(2)
    led = Ledger()
    show({"batch": auto_submit(led, by="batch")})
    results_tsv(led)
elif a.cmd == "agent-status":
    from .ledger import Ledger
    from .loop import log_agent_run
    r = log_agent_run(Ledger(), a.mode, a.exit, a.seconds, a.error)
    show(r)
    if not r["ok"]:
        print("research agent did nothing this run; if it ends within seconds every time, run `claude` then /login on goku")
elif a.cmd == "evaluate":
    from .guard import check_protected
    from .ledger import Ledger
    from .loop import (auto_submit, discard_unsubmitted, evaluate_submitted, results_tsv, review_live,
                       write_allocations)
    problems = check_protected()
    if problems:  # never promote anything while a limit is loosened
        show({"refused": problems})
        sys.exit(2)
    led = Ledger()
    show({"auto": auto_submit(led), "submitted": evaluate_submitted(led),
          "live": "skipped (--quick)" if a.quick else review_live(led),
          "discarded": discard_unsubmitted(led), "allocations": write_allocations(led)})
    results_tsv(led)
elif a.cmd == "shadow-tick":
    from .loop import shadow_tick
    print(f"logged {shadow_tick()} signals")
elif a.cmd == "fetch":
    from agent.alpaca import Alpaca
    from .data import fetch, fetch_stocks
    api = Alpaca()
    show({"crypto": fetch(api), "stocks": fetch_stocks(api)})
elif a.cmd == "recap":
    from .loop import recap
    show(recap())
elif a.cmd == "guard":
    from .guard import check_logs, check_protected, enforce_loop_scope
    lock = None
    if a.base:
        import subprocess
        r = subprocess.run(["git", "show", f"{a.base}:lab/protected.lock.json"], capture_output=True, text=True)
        lock = r.stdout if r.returncode == 0 else None   # base predates the lab: fall back to the local pin
    out = {"protected": check_protected(lock), "logs": check_logs(a.base)}
    if a.loop:
        out["reverted"] = enforce_loop_scope()
    show(out)
    sys.exit(1 if out["protected"] or out["logs"] else 0)
elif a.cmd == "lock":
    from .guard import write_lock
    write_lock()
    print("pinned lab/protected.lock.json")
