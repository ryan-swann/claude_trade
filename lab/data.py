"""Bar data for the lab: a local cache of 15-minute crypto bars, resampled for coarser timeframes.

Cache: $LAB_DATA_DIR (default ~/claude_trade_data/crypto), one `<BTCUSD>_15Min.csv.gz` per coin with
columns t,o,h,l,c,v (t = bar open time, UTC). It is never committed. `python -m lab fetch` fills it from
Alpaca's crypto data endpoint (read only; the lab never calls the trading endpoint).
"""
import hashlib
import os
import random
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

from . import limits, stock_limits

BASE_TF = "15Min"
ET = "America/New_York"


def data_dir():
    return Path(os.environ.get("LAB_DATA_DIR") or Path.home() / "claude_trade_data" / "crypto")


def flat(sym):
    return sym.replace("/", "")


def stock_dir():
    return Path(os.environ.get("LAB_STOCK_DATA_DIR") or data_dir().parent / "stocks")


def cache_path(sym, asset="crypto"):
    if asset == "stock":
        return stock_dir() / f"{sym}_{stock_limits.BASE_TF}.csv.gz"
    return data_dir() / f"{flat(sym)}_{BASE_TF}.csv.gz"


def _frame(rows):
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["o", "h", "l", "c", "v"], index=pd.DatetimeIndex([], tz="UTC"))
    df["t"] = pd.to_datetime(df["t"], utc=True)
    df = df.set_index("t").sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df[["o", "h", "l", "c", "v"]].astype(float)


def load_symbol(sym, asset="crypto"):
    p = cache_path(sym, asset)
    if not p.exists():
        return _frame([])
    return _frame(pd.read_csv(p).to_dict("records"))


def resample(df, timeframe):
    if timeframe in (BASE_TF, stock_limits.BASE_TF) or df.empty:
        return df
    rule = {"1Hour": "1h", "4Hour": "4h", "15Min": "15min"}[timeframe]
    out = df.resample(rule, label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"})
    return out.dropna(subset=["o"])


def regular_session(df):
    """Keep bars starting 9:30 AM to 3:55 PM New York time (5-minute IEX bars)."""
    if df.empty:
        return df
    loc = df.index.tz_convert(ET)
    hm = loc.hour * 60 + loc.minute
    return df[(hm >= 570) & (hm < 960) & (loc.dayofweek < 5)]


def with_session(df):
    """Add the New York trading date as a `session` column (stock plugins reset VWAP, opens etc. on it)."""
    df = df.copy()
    df["session"] = df.index.tz_convert(ET).strftime("%Y-%m-%d") if len(df) else pd.Series(dtype=str)
    return df


def prepare(df, timeframe, asset="crypto"):
    if asset == "stock":
        df = regular_session(df)
        if timeframe != stock_limits.BASE_TF and len(df):   # resample inside each session only
            df = pd.concat([resample(g, timeframe) for _, g in df.groupby(df.index.tz_convert(ET).date)])
        return with_session(df)
    return resample(df, timeframe)


def load(symbols, timeframe, end=None, asset="crypto"):
    """{symbol: DataFrame} of bars strictly before `end` (UTC)."""
    out = {}
    for s in symbols:
        df = prepare(load_symbol(s, asset), timeframe, asset)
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


RETRY_STATUSES = ("-> 429", "-> 500", "-> 502", "-> 503", "-> 504")


def _get(api, params, sleep=time.sleep, tries=7, base=1.0, cap=60.0, path="/v1beta3/crypto/us/bars"):
    """One bars page, retrying rate limits (429) and server errors with exponential backoff + jitter."""
    for attempt in range(tries):
        try:
            return api.data(path, params=params)
        except RuntimeError as e:
            transient = any(code in str(e) for code in RETRY_STATUSES)
            if not transient or attempt == tries - 1:
                raise
            sleep(min(cap, base * 2 ** attempt) * random.uniform(0.8, 1.2))
        except requests.RequestException:   # dropped connection or timeout
            if attempt == tries - 1:
                raise
            sleep(min(cap, base * 2 ** attempt) * random.uniform(0.8, 1.2))


def _save(sym, have, rows, now, asset="crypto"):
    mins = 5 if asset == "stock" else 15
    new = _frame([{k: r[k] for k in ("t", "o", "h", "l", "c", "v")} for r in rows])
    new = new[new.index + timedelta(minutes=mins) <= now]       # closed bars only
    if asset == "stock":
        new = regular_session(new)
    df = pd.concat([have, new]) if len(have) else new
    df = df[~df.index.duplicated(keep="last")].sort_index()
    out = df.reset_index().rename(columns={"index": "t"})
    out["t"] = out["t"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    # Write a temp file and rename it into place: readers (a lab batch or backtest running while the
    # 15-minute shadow fetch saves) then see the old file or the new one, never a half-written gzip.
    path = cache_path(sym, asset)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}.gz")
    try:
        out.to_csv(tmp, index=False)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
    return df, len(new)


def fetch(api, symbols=limits.SYMBOLS, start=limits.RESEARCH_START, now=None, sleep=time.sleep, pages_per_save=5):
    """Extend each coin's cache up to the last closed 15-minute bar. Returns {symbol: rows added}.

    Resumable: each coin starts after its last cached bar, and progress is saved every few pages, so a
    run cut short (rate limit, timeout, goku restart) loses at most a few pages and the next run picks
    up from there. One coin failing doesn't stop the others; it is reported as "error: ...".
    """
    data_dir().mkdir(parents=True, exist_ok=True)
    now = now or datetime.now(timezone.utc)
    added = {}
    for sym in symbols:
        have = load_symbol(sym)
        since = (have.index.max() + timedelta(minutes=15)) if len(have) else pd.Timestamp(start, tz="UTC")
        rows, token, pages, total = [], None, 0, 0
        try:
            while True:
                params = {"symbols": sym, "timeframe": BASE_TF, "start": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
                          "end": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "limit": 10000}
                if token:
                    params["page_token"] = token
                res = _get(api, params, sleep=sleep)
                rows.extend((res.get("bars") or {}).get(sym, []))
                token, pages = res.get("next_page_token"), pages + 1
                if rows and (not token or pages % pages_per_save == 0):
                    have, n = _save(sym, have, rows, now)
                    total, rows = total + n, []
                if not token:
                    break
            added[sym] = total
        except Exception as e:
            if rows:
                have, n = _save(sym, have, rows, now)
                total += n
            added[sym] = f"error after {total} new rows (resumes next run): {str(e)[:120]}"
    return added


def fetch_stocks(api, symbols=None, start=limits.RESEARCH_START, now=None, sleep=time.sleep, pages_per_save=5):
    """Extend each stock's 5-minute IEX cache (regular session only). Same resumable scheme as `fetch`."""
    symbols = symbols or stock_limits.STOCK_SYMBOLS
    stock_dir().mkdir(parents=True, exist_ok=True)
    now = now or datetime.now(timezone.utc)
    added = {}
    for sym in symbols:
        have = load_symbol(sym, "stock")
        since = (have.index.max() + timedelta(minutes=5)) if len(have) else pd.Timestamp(start, tz="UTC")
        rows, token, pages, total = [], None, 0, 0
        try:
            while True:
                params = {"symbols": sym, "timeframe": stock_limits.BASE_TF, "feed": "iex", "adjustment": "split",
                          "start": since.strftime("%Y-%m-%dT%H:%M:%SZ"), "end": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                          "limit": 10000}
                if token:
                    params["page_token"] = token
                res = _get(api, params, sleep=sleep, path="/v2/stocks/bars")
                rows.extend((res.get("bars") or {}).get(sym, []))
                token, pages = res.get("next_page_token"), pages + 1
                if rows and (not token or pages % pages_per_save == 0):
                    have, n = _save(sym, have, rows, now, "stock")
                    total, rows = total + n, []
                if not token:
                    break
            added[sym] = total
        except Exception as e:
            if rows:
                have, n = _save(sym, have, rows, now, "stock")
                total += n
            added[sym] = f"error after {total} new rows (resumes next run): {str(e)[:120]}"
    return added
