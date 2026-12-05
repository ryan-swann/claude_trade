"""Historical Alpaca crypto bars: download once, cache as Parquet, load as pandas.

Alpaca's crypto market data needs no API key (keys only raise the rate limit). The bars are Alpaca's own
venue, which is exactly what the live crypto sleeve sees and trades on, so volume and spread effects in
a backtest match live. History starts on 2021-01-01.

Cache layout (one file per symbol per month, so a nightly refresh only rewrites the current month):
    <DATA_DIR>/alpaca-crypto/1Min/BTC-USD/2024-03.parquet
DATA_DIR is $BACKTEST_DATA_DIR, else /mnt/project-files/data if it exists, else ./data (gitignored).

    python -m backtest.data download --symbols BTC/USD,ETH/USD --start 2021-01-01
    python -m backtest.data manifest    # sha256 of every cached file -> pins a data snapshot
"""
import argparse
import hashlib
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

URL = "https://data.alpaca.markets/v1beta3/crypto/us/bars"
SYMBOLS = ["BTC/USD", "ETH/USD", "SOL/USD", "XRP/USD", "DOGE/USD", "LINK/USD", "AVAX/USD", "LTC/USD"]
FIRST = "2021-01-01"


def data_dir():
    if os.environ.get("BACKTEST_DATA_DIR"):
        return Path(os.environ["BACKTEST_DATA_DIR"])
    shared = Path("/mnt/project-files/data")
    return shared if shared.exists() else Path(__file__).resolve().parent.parent / "data"


def sym_dir(symbol, timeframe="1Min"):
    return data_dir() / "alpaca-crypto" / timeframe / symbol.replace("/", "-")


def _session():
    s = requests.Session()
    key, secret = os.environ.get("ALPACA_API_KEY"), os.environ.get("ALPACA_SECRET_KEY")
    if key and secret:  # optional: higher rate limit. Data endpoint only; never used to trade here.
        s.headers.update({"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret})
    return s


def fetch(symbol, start, end, timeframe="1Min", session=None):
    """All bars in [start, end) as a DataFrame indexed by UTC time, columns o,h,l,c,v,n,vw."""
    s = session or _session()
    rows, token = [], None
    while True:
        params = {"symbols": symbol, "timeframe": timeframe, "start": start, "end": end, "limit": 10000}
        if token:
            params["page_token"] = token
        for attempt in range(6):
            r = s.get(URL, params=params, timeout=60)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            break
        else:
            r.raise_for_status()
        js = r.json()
        rows.extend((js.get("bars") or {}).get(symbol, []))
        token = js.get("next_page_token")
        if not token:
            break
    if not rows:
        return pd.DataFrame(columns=["o", "h", "l", "c", "v", "n", "vw"], index=pd.DatetimeIndex([], tz="UTC"))
    df = pd.DataFrame(rows)
    df.index = pd.to_datetime(df.pop("t"), utc=True)
    df.index.name = "t"
    return df[["o", "h", "l", "c", "v", "n", "vw"]].astype(float).sort_index()


def months(start, end):
    m = pd.Timestamp(start).to_period("M")
    last = pd.Timestamp(end).to_period("M")
    while m <= last:
        yield m
        m += 1


SETTLE = pd.Timedelta(minutes=15)      # a month file is final once written this long after the month ended


def is_final(path, m):
    """True if the cached file for month `m` was written after the month ended, so it holds every bar.

    A file saved while its month was still running is partial. It must not count as a finished month
    later, or the gap stays in the cache for good (a CI cache restored from Nov 29 kept Nov 30 out of
    the replay, which then "missed" two live buys). File times survive actions/cache (tar keeps them).
    """
    if not path.exists():
        return False
    written = pd.Timestamp(path.stat().st_mtime, unit="s", tz="UTC")
    return written >= (m + 1).start_time.tz_localize("UTC") + SETTLE


def download(symbols=SYMBOLS, start=FIRST, end=None, timeframe="1Min", workers=4, refresh_current=True):
    """Fill the cache month by month. Months already on disk are skipped only if fetched after they ended."""
    end = end or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    jobs = []
    for sym in symbols:
        d = sym_dir(sym, timeframe)
        d.mkdir(parents=True, exist_ok=True)
        for m in months(start, end):
            path = d / f"{m}.parquet"
            if path.exists() and (is_final(path, m) or not refresh_current):
                continue
            jobs.append((sym, m, path))

    def run(job):
        sym, m, path = job
        a = m.start_time.tz_localize("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
        b = (m + 1).start_time.tz_localize("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
        df = fetch(sym, a, b, timeframe)
        tmp = path.with_suffix(".tmp")
        df.to_parquet(tmp)
        tmp.replace(path)
        return sym, str(m), len(df)

    with ThreadPoolExecutor(workers) as ex:
        for sym, m, n in ex.map(run, jobs):
            print(f"{sym} {m}: {n} bars", flush=True)
    return len(jobs)


def _utc(x):
    """UTC Timestamp from a naive or tz-aware value (pandas 3 refuses tz= on an aware one)."""
    t = pd.Timestamp(x)
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def load(symbol, start=None, end=None, timeframe="1Min"):
    d = sym_dir(symbol, timeframe)
    files = sorted(d.glob("*.parquet"))
    if start:
        files = [f for f in files if f.stem >= _utc(start).strftime("%Y-%m")]
    if end:
        files = [f for f in files if f.stem <= _utc(end).strftime("%Y-%m")]
    if not files:
        raise FileNotFoundError(f"no cached bars for {symbol} in {d}; run `python -m backtest.data download`")
    parts = [x for x in (pd.read_parquet(f) for f in files) if len(x)]
    if not parts:
        return pd.DataFrame(columns=["o", "h", "l", "c", "v", "n", "vw"], dtype=float,
                            index=pd.DatetimeIndex([], tz="UTC", name="t"))
    df = pd.concat(parts).astype(float).sort_index()
    df = df[~df.index.duplicated()]
    if start:
        df = df[df.index >= _utc(start)]
    if end:
        df = df[df.index < _utc(end)]
    return df


def resample(df, rule="15min"):
    """1-minute bars -> `rule` bars (left-labelled, like Alpaca). Empty periods are dropped (no trades)."""
    out = df.resample(rule, label="left", closed="left").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"})
    return out.dropna(subset=["o"])


QUOTES_URL = "https://data.alpaca.markets/v1beta3/crypto/us/quotes"


def spread_samples(symbols=SYMBOLS, start=FIRST, end=None, per_month=4, workers=6):
    """Median quoted spread (ask-bid)/mid per symbol per month, from a few 1000-quote samples a month.

    Alpaca's own book is thin, so its spread is the biggest cost after fees (0.03% to 0.8% round trip
    depending on coin and year). Saved to <DATA_DIR>/alpaca-crypto/spreads.json; months already sampled
    are kept.
    """
    import random
    import statistics
    path = data_dir() / "alpaca-crypto" / "spreads.json"
    have = json.loads(path.read_text()) if path.exists() else {}
    end = end or datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now_m = str(pd.Timestamp.now(tz="UTC").tz_localize(None).to_period("M"))
    jobs = [(s, str(m)) for s in symbols for m in months(start, end) if str(m) not in have.get(s, {}) or str(m) == now_m]
    sess = _session()

    def run(job):
        sym, m = job
        rnd = random.Random(f"{sym}{m}")       # fixed sample times: reproducible
        p = pd.Period(m, "M")
        vals = []
        for _ in range(per_month):
            day = min(p.days_in_month, 28)
            t = p.start_time + pd.Timedelta(days=rnd.randrange(day), hours=rnd.randrange(24))
            if t > pd.Timestamp.now():
                continue
            r = sess.get(QUOTES_URL, params={"symbols": sym, "start": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
                                             "limit": 1000}, timeout=60)
            if r.status_code != 200:
                continue
            q = (r.json().get("quotes") or {}).get(sym, [])
            vals += [(x["ap"] - x["bp"]) / ((x["ap"] + x["bp"]) / 2) for x in q if x.get("ap", 0) > 0 and x.get("bp", 0) > 0
                     and x["ap"] >= x["bp"]]
        return sym, m, (statistics.median(vals) if vals else None)

    with ThreadPoolExecutor(workers) as ex:
        for sym, m, v in ex.map(run, jobs):
            if v is not None:
                have.setdefault(sym, {})[m] = round(v, 6)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(have, indent=1, sort_keys=True))
    return have


def load_spreads():
    """{symbol: pandas Series of monthly median spread indexed by Period}. Empty if never sampled."""
    path = data_dir() / "alpaca-crypto" / "spreads.json"
    if not path.exists():
        return {}
    raw = json.loads(path.read_text())
    return {s: pd.Series({pd.Period(k, "M"): v for k, v in d.items()}).sort_index() for s, d in raw.items()}


def to_lab_cache(symbols=SYMBOLS, out_dir=None):
    """Write the strategy lab's 15-minute cache (lab/data.py format) from the 1-minute cache."""
    from lab import data as labdata
    out = Path(out_dir) if out_dir else labdata.data_dir()
    out.mkdir(parents=True, exist_ok=True)
    for s in symbols:
        df = resample(load(s), "15min").reset_index()
        df["t"] = df["t"].dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        df[["t", "o", "h", "l", "c", "v"]].to_csv(out / f"{s.replace('/', '')}_15Min.csv.gz", index=False)
    return out


def manifest(timeframe="1Min"):
    """{path: sha256} for every cached file, so a result can name the exact data it ran on."""
    root = data_dir() / "alpaca-crypto" / timeframe
    out = {}
    for f in sorted(root.glob("*/*.parquet")):
        out[str(f.relative_to(root))] = hashlib.sha256(f.read_bytes()).hexdigest()[:16]
    digest = hashlib.sha256(json.dumps(out, sort_keys=True).encode()).hexdigest()[:16]
    return {"timeframe": timeframe, "files": len(out), "digest": digest, "hashes": out}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m backtest.data")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("download")
    d.add_argument("--symbols", default=",".join(SYMBOLS))
    d.add_argument("--start", default=FIRST)
    d.add_argument("--end", default=None)
    d.add_argument("--timeframe", default="1Min")
    d.add_argument("--workers", type=int, default=4)
    sub.add_parser("manifest")
    sub.add_parser("spreads")
    lc = sub.add_parser("lab-cache")
    lc.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "download":
        n = download(a.symbols.split(","), a.start, a.end, a.timeframe, a.workers)
        print(f"done: {n} month files written under {data_dir()}")
    elif a.cmd == "spreads":
        sp = spread_samples()
        print({k: f"{pd.Series(v).median():.4%}" for k, v in sp.items()})
    elif a.cmd == "lab-cache":
        print(f"wrote lab cache to {to_lab_cache(out_dir=a.out)}")
    else:
        m = manifest()
        print(json.dumps({k: v for k, v in m.items() if k != "hashes"}))


if __name__ == "__main__":
    sys.exit(main())
