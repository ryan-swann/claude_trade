"""Bar data for the lab: a local cache of 15-minute crypto bars, resampled for coarser timeframes.

Cache: $LAB_DATA_DIR (default ~/claude_trade_data/crypto), one `<BTCUSD>_15Min.csv.gz` per coin with
columns t,o,h,l,c,v (t = bar open time, UTC). It is never committed. `python -m lab fetch` fills it from
Alpaca's crypto data endpoint (read only; the lab never calls the trading endpoint).
"""
import hashlib
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from . import limits

BASE_TF = "15Min"


def data_dir():
    return Path(os.environ.get("LAB_DATA_DIR") or Path.home() / "claude_trade_data" / "crypto")


def flat(sym):
    return sym.replace("/", "")


def cache_path(sym):
    return data_dir() / f"{flat(sym)}_{BASE_TF}.csv.gz"


def _frame(rows):
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["o", "h", "l", "c", "v"], index=pd.DatetimeIndex([], tz="UTC"))
    df["t"] = pd.to_datetime(df["t"], utc=True)
    df = df.set_index("t").sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df[["o", "h", "l", "c", "v"]].astype(float)


def load_symbol(sym):
    p = cache_path(sym)
    if not p.exists():
        return _frame([])
    return _frame(pd.read_csv(p).to_dict("records"))


def resample(df, timeframe):
    if timeframe == BASE_TF or df.empty:
        return df
    rule = {"1Hour": "1h", "4Hour": "4h"}[timeframe]
    out = df.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"})
    return out.dropna(subset=["o"])


def load(symbols, timeframe, end=None):
    """{symbol: DataFrame} of bars strictly before `end` (UTC)."""
    out = {}
    for s in symbols:
        df = resample(load_symbol(s), timeframe)
        if end is not None:
            df = df[df.index < pd.Timestamp(end, tz="UTC")]
        out[s] = df
    return out


def fingerprint(bars_by_symbol, start, end):
    """Short hash of exactly the bars a run used, so any result can be reproduced and checked."""
    h = hashlib.sha256()
    a, b = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC")
    for s in sorted(bars_by_symbol):
        df = bars_by_symbol[s]
        df = df[(df.index >= a) & (df.index < b)]
        h.update(f"{s}:{len(df)}:{df.index.min()}:{df.index.max()}:{round(float(df['c'].sum()), 6) if len(df) else 0}".encode())
    return h.hexdigest()[:16]


def fetch(api, symbols=limits.SYMBOLS, start=limits.RESEARCH_START, now=None):
    """Extend each coin's cache up to the last closed 15-minute bar. Returns {symbol: rows added}."""
    data_dir().mkdir(parents=True, exist_ok=True)
    now = now or datetime.now(timezone.utc)
    added = {}
    for sym in symbols:
        have = load_symbol(sym)
        since = (have.index.max() + timedelta(minutes=15)) if len(have) else pd.Timestamp(start, tz="UTC")
        rows, token = [], None
        while True:
            params = {"symbols": sym, "timeframe": BASE_TF, "start": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
                      "end": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "limit": 10000}
            if token:
                params["page_token"] = token
            res = api.data("/v1beta3/crypto/us/bars", params=params)
            rows.extend((res.get("bars") or {}).get(sym, []))
            token = res.get("next_page_token")
            if not token:
                break
        new = _frame([{k: r[k] for k in ("t", "o", "h", "l", "c", "v")} for r in rows])
        new = new[new.index + timedelta(minutes=15) <= now]       # closed bars only
        df = pd.concat([have, new])
        df = df[~df.index.duplicated(keep="last")].sort_index()
        out = df.reset_index().rename(columns={"index": "t"})
        out["t"] = out["t"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        out.to_csv(cache_path(sym), index=False)
        added[sym] = len(new)
    return added
