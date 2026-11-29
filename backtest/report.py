"""Markdown summaries of saved results, for PR comments and the nightly run.

    python -m backtest.report pr --head results/head.json [--base results/base.json] [--gate gate.txt]
    python -m backtest.report live results/live-....json
"""
import json
import sys
from pathlib import Path

MARK = "<!-- backtest-bot -->"


def _row(name, m):
    rp = f"{m['random_mean']:+.2%} (p={m['random_p']:.2f})" if "random_p" in m else "n/a"
    return (f"| {name} | {m['trades']} | {m['win_rate']:.0%} | {m['mean']:+.2%} | {rp} | {m['total_pct']:+.2%} | "
            f"{m['max_dd_pct']:.2%} | {m['sharpe']:.2f} |")


HEADER = ("| run | trades | win rate | avg net/trade | random entries | P/L (% of equity) | max drawdown | Sharpe |\n"
          "|---|---|---|---|---|---|---|---|")


def live_table(res, label=""):
    lines = []
    for costs, r in res["runs"].items():
        lines.append(_row(f"{label}{costs} costs", r["metrics"]))
    return lines


def pr(head, base=None, gate=None):
    h = json.loads(Path(head).read_text())
    cfg = h["record"]["config"]
    out = [MARK, "### Crypto backtest (live sleeve replay, news off)", "",
           f"Window {cfg['start']} to {cfg['end']}, data snapshot `{h['record']['data_digest']}`, "
           f"commit `{h['record']['commit']}`, seed {h['record']['seed']}.", "", HEADER]
    out += live_table(h, "this PR, ")
    if base and Path(base).exists():
        out += live_table(json.loads(Path(base).read_text()), "base branch, ")
    if gate and Path(gate).exists():
        out += ["", "```", Path(gate).read_text().strip(), "```"]
    out += ["", "_avg net/trade is after fees, spread and slippage. \"random entries\" is the same exits on random "
            "bars: beating it (small p) is what shows timing skill. See docs/backtesting.md._"]
    return "\n".join(out)


def live(path):
    h = json.loads(Path(path).read_text())
    cfg = h["record"]["config"]
    out = [f"### Crypto live-sleeve replay {cfg['start']} to {cfg['end']}", "", HEADER] + live_table(h)
    return "\n".join(out)


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(prog="python -m backtest.report")
    ap.add_argument("kind", choices=["pr", "live"])
    ap.add_argument("path", nargs="?")
    ap.add_argument("--head")
    ap.add_argument("--base")
    ap.add_argument("--gate")
    a = ap.parse_args()
    print(pr(a.head, a.base, a.gate) if a.kind == "pr" else live(a.path))
    sys.exit(0)
