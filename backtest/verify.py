"""Check the replay against what the live sleeve actually did (journal/<date>-crypto.jsonl).

For every live crypto buy in the journal, the replay must also have seen a live entry signal for that
coin within a tick of it, using the same settings. A mismatch means the backtest is not testing the
strategy that trades (or the live loop saw data the replay can't). Run it once crypto has live trades:

    python -m backtest.verify            # all journal days with crypto buys
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from agent import config, crypto

from . import data, replay


def journal_buys(journal_dir=None):
    d = Path(journal_dir or config.JOURNAL_DIR)
    out = []
    for f in sorted(d.glob("*-crypto.jsonl")):
        for line in f.read_text().splitlines():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            if r.get("action") == "buy" and r.get("result") in ("submitted", "would enter") and r.get("time"):
                out.append(r)
    return out


class CacheGap(RuntimeError):
    """The cached bars stop before a live buy: the replay can't see what live saw. Not a strategy miss."""


def check(buys=None, C=None, tolerance_ticks=1):
    """Returns (matched, total, misses). Uses current settings unless C is given."""
    buys = journal_buys() if buys is None else buys
    C = C or crypto.crypto_params()
    spreads = data.load_spreads()
    misses, matched = [], 0
    for b in buys:
        sym, t = b["symbol"], pd.Timestamp(b["time"]).tz_convert("UTC")
        a = t.floor("5min") - pd.Timedelta(minutes=5 * tolerance_ticks)
        e = t.floor("5min") + pd.Timedelta(minutes=5 * (tolerance_ticks + 1))
        m1 = data.load(sym, a - pd.Timedelta(days=3), e + pd.Timedelta(hours=1))
        if m1.empty or m1.index.max() < t.floor("5min") - pd.Timedelta(minutes=15):
            last = m1.index.max() if len(m1) else None
            raise CacheGap(f"cached {sym} bars end at {last}, before the live buy at {t}: refresh the cache "
                           "(python -m backtest.data download)")
        c = replay.precompute(sym, m1, a, e, C, spreads.get(sym))
        if c.ok.any():
            matched += 1
        else:
            misses.append({"symbol": sym, "time": b["time"], "signal": b.get("signal")})
    return matched, len(buys), misses


if __name__ == "__main__":
    m, n, miss = check()
    print(f"replay matched {m}/{n} live crypto buys")
    for x in miss[:20]:
        print("  miss:", x)
    sys.exit(0 if n == 0 or m / n >= 0.9 else 1)
