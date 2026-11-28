"""Fetch 5-minute bars (incl. extended hours) for the Reddit-strategy backtest. Run on goku from the repo root:
    .venv/bin/python research/reddit_strategies/fetch.py 2026-03-01 2026-11-26 SPY QQQ NVDA TSLA AMD META COIN
Writes research/reddit_strategies/bars5.pkl; then `cd research/reddit_strategies && python bt.py` (and rob.py).
Note: the agent's client uses the free IEX feed, so volumes are a slice of the tape and volume filters
read lower than in results.json, which came from SIP bars."""
import os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", ".."))
from agent.alpaca import Client  # read-only market data calls

start, end, syms = sys.argv[1], sys.argv[2], sys.argv[3:]
c, rows = Client(), []
for s in syms:
    for x in c.bars([s], "5Min", start + "T00:00:00Z", end + "T23:59:00Z").get(s, []):
        rows.append((s, x["t"], x["o"], x["h"], x["l"], x["c"], x["v"]))
df = pd.DataFrame(rows, columns=["sym", "t", "o", "h", "l", "c", "v"]).drop_duplicates(["sym", "t"])
df["t"] = pd.to_datetime(df.t).dt.tz_convert("America/New_York")
df.sort_values(["sym", "t"]).to_pickle(os.path.join(HERE, "bars5.pkl"))
print(df.groupby("sym").size())
