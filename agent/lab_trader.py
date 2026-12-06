"""Paper orders for strategy-lab plugins (trial, paper and promoted stages). Runs inside `crypto-tick`.

The lab decides *which* strategies may trade and how much (lablog/allocations.json, written by code
from the hash-chained research log). This module turns their signals into small paper orders, using
the same paper-locked client and the crypto sleeve's hard limits:
- all crypto together (sleeve + lab) stays under `crypto.MAX_ALLOC_PCT` of equity;
- no new lab entries once the whole crypto book is down `crypto.MAX_DAILY_LOSS_PCT` today, or the lab
  alone is down `trial_limits.LAB_DAILY_LOSS_PCT`;
- one owner per coin: the lab never buys a coin that is held or has open orders, and the sleeve leaves
  lab-owned coins alone (Alpaca nets positions per symbol, so shared coins couldn't be attributed);
- a strategy only trades if its file still hashes to the version the lab approved.

Every lab order's client id is `agent-crypto-lab-<b|s|x>-<COIN>-<ts>-<strategy>`, and every buy, exit and
skip is journaled to `journal/<date>-lab-trades.jsonl` with the signal bar, price, size and net P/L.
Those real fills, not a replay, decide whether a trial strategy graduates or is retired (lab/loop.py).
"""
import json
import time
from datetime import datetime, timedelta, timezone

from . import config, crypto

LAB_PREFIX = f"{crypto.CLIENT_PREFIX}lab-"
ALLOC_FILE = config.ROOT / "lablog" / "allocations.json"


def _now():
    return datetime.now(timezone.utc)


def journal_path(day=None):
    return config.JOURNAL_DIR / f"{day or crypto._today_et()}-lab-trades.jsonl"


def journal(entry):
    config.JOURNAL_DIR.mkdir(exist_ok=True)
    with open(journal_path(), "a") as f:
        f.write(json.dumps({"time": _now().isoformat(), **entry}) + "\n")


def all_rows():
    rows = []
    for p in sorted(config.JOURNAL_DIR.glob("*-lab-trades.jsonl")):
        for line in p.read_text().splitlines():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return rows


def fills(name=None, since=None, rows=None):
    """Closed lab trades (real paper fills, net of fees), oldest first."""
    out = []
    for r in rows if rows is not None else all_rows():
        if r.get("action") != "exit" or r.get("dry_run") or r.get("pl") is None:
            continue
        if name and r.get("strategy") != name:
            continue
        if since and r.get("time", "") < str(since):
            continue
        out.append(r)
    return out


def realized_today(rows=None):
    day = crypto._today_et()
    rows = rows if rows is not None else (
        [json.loads(x) for x in journal_path(day).read_text().splitlines() if x.strip()] if journal_path(day).exists() else [])
    return sum(float(r.get("pl") or 0) for r in rows if r.get("action") == "exit" and not r.get("dry_run"))


def strategy_of(coid):
    coid = str(coid or "")
    return coid.rsplit("-", 1)[1] if coid.startswith(LAB_PREFIX) else None


def owners(orders):
    """{"BTC/USD": (strategy or None, last filled buy)} from the most recent filled agent buy per coin."""
    last = {}
    for o in orders:
        if o.get("side") != "buy" or not o.get("filled_at"):
            continue
        sym = crypto.pair(o["symbol"])
        if sym not in last or o["filled_at"] > last[sym]["filled_at"]:
            last[sym] = o
    return {s: (strategy_of(o.get("client_order_id")), o) for s, o in last.items()}


def lab_symbols(orders, positions):
    """Held coins whose position was opened by a lab order."""
    own = owners(orders)
    return {crypto.pair(p["symbol"]) for p in positions if crypto.is_crypto_position(p)
            and own.get(crypto.pair(p["symbol"]), (None,))[0]}


def load_allocations():
    try:
        a = json.loads(ALLOC_FILE.read_text())
    except (OSError, ValueError):
        return None
    return a if a.get("live_orders") else {**a, "strategies": {}}


def _load(name, want_hash):
    from lab import plugin
    try:
        s, h = plugin.load(name)
    except Exception as e:
        return None, f"no longer loads: {str(e)[:120]}"
    if want_hash and h != want_hash:
        return None, "file changed since the lab approved it"
    return s, None


def live_bars(api, symbols, timeframe, now):
    """Closed bars per symbol: the lab's 15-minute cache, topped up from Alpaca, resampled."""
    import pandas as pd
    from lab import data as labdata
    from lab import trial_limits as T
    floor = pd.Timestamp(now) - pd.Timedelta(days=T.LIVE_HISTORY_DAYS)
    out = {}
    for sym in symbols:
        p = labdata.cache_path(sym)
        df = None
        if p.exists():
            df = pd.read_csv(p)
            df["t"] = pd.to_datetime(df["t"], utc=True)
            df = df.set_index("t")[["o", "h", "l", "c", "v"]].astype(float)
            df = df[df.index >= floor]
        start = df.index.max() if df is not None and len(df) else pd.Timestamp(now) - pd.Timedelta(days=30)
        start = max(start, pd.Timestamp(now) - pd.Timedelta(days=30))
        recent = crypto.bars(api, [sym], start.strftime("%Y-%m-%dT%H:%M:%SZ")).get(sym, [])
        new = labdata._frame([{k: b[k] for k in ("t", "o", "h", "l", "c", "v")} for b in recent])
        df = pd.concat([df, new]) if df is not None and len(df) else new
        df = df[~df.index.duplicated(keep="last")].sort_index()
        df = labdata.resample(df, timeframe)
        mins = labdata.limits.TIMEFRAMES[timeframe]   # lab.data's own limits module
        df = df[df.index + pd.Timedelta(minutes=mins) <= pd.Timestamp(now)]   # closed bars only
        out[sym] = df
    return out


def entry_signal(s, df, now, fresh_min):
    """(bar_time, why) if the last closed bar signals an entry that is still fresh, else None."""
    import pandas as pd
    from lab import engine, limits
    if df is None or len(df) < 3:
        return None
    t = df.index[-1]
    closed = t + pd.Timedelta(minutes=limits.TIMEFRAMES[s.timeframe])
    if pd.Timestamp(now) - closed > pd.Timedelta(minutes=fresh_min):
        return None
    if not engine.signals(s, df)[-1]:
        return None
    return t.isoformat(), f"{s.name} signal on the {s.timeframe} bar closing {closed:%H:%M} UTC"


def exit_reason(*, price, entry, opened_at, now, s):
    from lab import limits
    if price >= entry * (1 + s.tp_pct):
        return "target"
    if price <= entry * (1 - s.stop_pct):
        return "stop (code)"
    hold = timedelta(minutes=int(s.max_hold_bars) * limits.TIMEFRAMES[s.timeframe])
    if opened_at and now - opened_at >= hold:
        return f"time stop after {hold}"
    return None


def _sell(api, sym, qty, name, why, *, entry, price, opened_at, equity, dry_run):
    if not dry_run:
        for o in api.orders(status="open"):
            if crypto.pair(o.get("symbol")) == sym and str(o.get("client_order_id", "")).startswith(LAB_PREFIX):
                try:
                    api.cancel_order(o["id"])
                except RuntimeError:
                    pass
        coid = f"{LAB_PREFIX}x-{crypto.flat(sym)}-{int(time.time())}-{name}"
        for attempt in range(4):
            try:
                api.submit_order(symbol=sym, qty=str(qty), side="sell", type="market", time_in_force="gtc",
                                 client_order_id=coid)
                break
            except RuntimeError as e:
                if attempt == 3:
                    journal({"strategy": name, "symbol": sym, "action": "exit", "result": f"error: {str(e)[:200]}"})
                    return
                time.sleep(1.5)
    qty = float(qty)
    pl = crypto.net_pl(entry, price, qty)
    journal({"strategy": name, "symbol": sym, "action": "exit", "qty": qty, "entry": entry, "price": price,
             "pl": round(pl, 2), "ret": round(pl / (entry * qty), 6) if entry and qty else 0.0, "result": why,
             "opened_at": opened_at.isoformat() if opened_at else None, "equity": equity, "dry_run": dry_run})
    print(f"[lab] sell {sym} x{qty} @~{price} for {name}: {why}, net {pl:+.2f}")


def reconcile_stops(orders, rows, equity):
    """Journal lab exits that Alpaca did itself (a resting lab stop filled)."""
    logged = {r.get("order_id") for r in rows if r.get("action") == "exit"}
    for o in orders:
        coid = str(o.get("client_order_id", ""))
        if not coid.startswith(f"{LAB_PREFIX}s-") or o.get("status") != "filled" or o["id"] in logged:
            continue
        buys = [b for b in orders if crypto.pair(b["symbol"]) == crypto.pair(o["symbol"]) and b.get("side") == "buy"
                and b.get("filled_at") and b["filled_at"] < o["filled_at"]]
        if not buys:
            continue
        b = max(buys, key=lambda x: x["filled_at"])
        entry, qty, px = float(b["filled_avg_price"]), float(o["filled_qty"]), float(o["filled_avg_price"])
        pl = crypto.net_pl(entry, px, qty)
        journal({"strategy": strategy_of(coid), "symbol": crypto.pair(o["symbol"]), "action": "exit", "qty": qty,
                 "entry": entry, "price": px, "pl": round(pl, 2), "ret": round(pl / (entry * qty), 6) if qty else 0.0,
                 "result": "stop (resting order filled)", "order_id": o["id"], "filled_at": o["filled_at"],
                 "opened_at": b["filled_at"], "equity": equity})


def ensure_stops(api, C, dry_run=False):
    """Every lab-owned coin gets a resting GTC stop-limit at its strategy's stop. Returns open agent orders."""
    positions = api.positions()
    own = owners(crypto.agent_orders(api))
    open_orders = [o for o in api.orders(status="open") if str(o.get("client_order_id", "")).startswith(crypto.CLIENT_PREFIX)]
    for p in positions:
        sym = crypto.pair(p["symbol"])
        name = own.get(sym, (None,))[0]
        if not crypto.is_crypto_position(p) or not name:
            continue
        if any(crypto.pair(o.get("symbol")) == sym and o.get("side") == "sell" for o in open_orders):
            continue
        s, _ = _load(name, None)
        stop = float(p["avg_entry_price"]) * (1 - (s.stop_pct if s else C["crypto_stop_pct"]))
        if not dry_run:
            try:
                api.submit_order(symbol=sym, qty=str(p["qty"]), side="sell", type="stop_limit",
                                 stop_price=crypto._px(stop), limit_price=crypto._px(stop * 0.99), time_in_force="gtc",
                                 client_order_id=f"{LAB_PREFIX}s-{crypto.flat(sym)}-{int(time.time())}-{name}")
            except RuntimeError as e:
                journal({"strategy": name, "symbol": sym, "action": "stop", "result": f"error: {str(e)[:200]}"})
                continue
        journal({"strategy": name, "symbol": sym, "action": "stop", "stop": crypto._px(stop), "result": "placed",
                 "dry_run": dry_run})
    return open_orders


def tick(api, C, dry_run=False, now=None, bars_fn=None):
    """One pass: reconcile, exits, stops, then entries for every allocated lab strategy."""
    from lab import trial_limits as T
    now = now or _now()
    bars_fn = bars_fn or (lambda syms, tf: live_bars(api, syms, tf, now))
    account = api.account()
    equity = float(account["equity"])
    positions = api.positions()
    orders = crypto.agent_orders(api)
    rows = all_rows()
    reconcile_stops(orders, rows, equity)
    alloc = load_allocations()
    allowed = {k: v for k, v in (alloc or {}).get("strategies", {}).items() if v.get("asset", "crypto") == "crypto"}
    own = owners(orders)
    held = [p for p in positions if crypto.is_crypto_position(p)]
    mine = {crypto.pair(p["symbol"]): p for p in held if own.get(crypto.pair(p["symbol"]), (None,))[0]}
    q = crypto.quotes(api, sorted(set(mine) | set(C["crypto_symbols"]))) if (mine or allowed) else {}

    # 1. Exits, by each strategy's own stop / target / time stop. A strategy that left the allocations
    # (retired) or whose file no longer matches is closed out.
    for sym, p in mine.items():
        name, buy = own[sym]
        bid = (q.get(sym) or (0, 0))[0] or float(p.get("current_price") or 0)
        entry, opened_at = float(p["avg_entry_price"]), crypto._ts(buy.get("filled_at"))
        s, err = _load(name, (allowed.get(name) or {}).get("hash"))
        if alloc is not None and name not in allowed:
            why = "strategy no longer allocated (retired)"
        elif s is None:
            why = f"strategy {err}"
        elif bid > 0:
            why = exit_reason(price=bid, entry=entry, opened_at=opened_at, now=now, s=s)
        else:
            why = None   # no price: the resting stop still protects it
        if why:
            _sell(api, sym, p["qty"], name, why, entry=entry, price=bid, opened_at=opened_at, equity=equity, dry_run=dry_run)
    if mine and not dry_run:
        positions = api.positions()
        held = [p for p in positions if crypto.is_crypto_position(p)]
        mine = {crypto.pair(p["symbol"]): p for p in held if own.get(crypto.pair(p["symbol"]), (None,))[0]}
    open_orders = ensure_stops(api, C, dry_run)

    # 2. Entries.
    if not allowed:
        return
    if not C["crypto_enabled"] or not config.P.get("lab_orders_enabled", True):
        return
    rows = all_rows()
    day_rows = [r for r in rows if r.get("time", "")[:10] >= (now - timedelta(days=2)).date().isoformat()]
    sleeve_pl = crypto.crypto_day_pl(crypto.journal_rows(), positions)
    lab_pl = realized_today()
    lab_unreal = sum(float(p.get("unrealized_pl") or 0) for p in mine.values())
    busy = {crypto.pair(p["symbol"]) for p in held} | {crypto.pair(o.get("symbol")) for o in open_orders}
    exposure = sum(abs(float(p.get("market_value") or 0)) for p in held)
    cash = float(account.get("non_marginable_buying_power") or account.get("cash") or 0)
    acted = {(r.get("strategy"), r.get("symbol"), r.get("bar")) for r in day_rows if r.get("bar")}
    n_lab = len(mine)
    bought = False
    per_strategy = {}
    for sym in mine:
        per_strategy[own[sym][0]] = per_strategy.get(own[sym][0], 0) + 1
    for name, a in sorted(allowed.items(), key=lambda kv: -kv[1].get("cap_pct", 0)):
        s, err = _load(name, a.get("hash"))
        if s is None:
            continue
        syms = [x for x in s.symbols if x in C["crypto_symbols"]]
        if not syms:
            continue
        bars = bars_fn(syms, s.timeframe)
        for sym in syms:
            sig = entry_signal(s, bars.get(sym), now, T.ENTRY_FRESH_MIN)
            if not sig or (name, sym, sig[0]) in acted:
                continue
            bar, why = sig
            acted.add((name, sym, bar))
            entry = {"strategy": name, "stage": a.get("stage"), "symbol": sym, "action": "buy", "bar": bar,
                     "signal": why, "equity": equity, "dry_run": dry_run}
            reason = None
            if equity and (sleeve_pl + lab_pl) / equity <= -crypto.MAX_DAILY_LOSS_PCT:
                reason = "crypto daily loss limit hit"
            elif equity and (lab_pl + lab_unreal) / equity <= -T.LAB_DAILY_LOSS_PCT:
                reason = "lab daily loss limit hit"
            elif n_lab >= T.LAB_MAX_POSITIONS:
                reason = "max lab positions reached"
            elif per_strategy.get(name, 0) >= T.POSITIONS_PER_STRATEGY:
                reason = "strategy already holds its max positions"
            elif sym in busy:
                reason = "coin busy (held or has open orders)"
            bid, ask = q.get(sym) or (0, 0)
            if not reason and not (bid > 0 and ask >= bid):
                reason = "no quote"
            spread = (ask - bid) / ((ask + bid) / 2) if not reason else 0
            if not reason and spread > C["crypto_max_spread_pct"]:
                reason = "spread too wide"
            budget = min(equity * float(a.get("cap_pct", 0)) / T.POSITIONS_PER_STRATEGY,
                         equity * crypto.MAX_ALLOC_PCT - exposure, cash * 0.98, crypto.MAX_ORDER_NOTIONAL)
            budget /= (1 + crypto.TAKER_FEE)
            if not reason and budget < 10:
                reason = "no room under the crypto cap / buying power"
            if reason:
                entry["result"] = f"skipped: {reason}"
                journal(entry)
                continue
            qty = int(budget / ask * 1e6) / 1e6
            limit = ask * 1.001
            entry.update(qty=qty, price=ask, limit=crypto._px(limit), spread_pct=round(spread, 5),
                         stop=crypto._px(ask * (1 - s.stop_pct)), target=crypto._px(ask * (1 + s.tp_pct)),
                         est_fees=round(2 * crypto.TAKER_FEE * ask * qty, 2))
            if dry_run:
                entry["result"] = "would enter"
            else:
                coid = f"{LAB_PREFIX}b-{crypto.flat(sym)}-{int(time.time())}-{name}"
                res = api.submit_order(symbol=sym, qty=str(qty), side="buy", type="limit", limit_price=crypto._px(limit),
                                       time_in_force="ioc", client_order_id=coid)
                entry.update(result="submitted", order_id=res.get("id"), client_order_id=coid)
            journal(entry)
            print(f"[lab] buy {sym} x{qty} for {name} ({a.get('stage')}): {entry['result']}")
            busy.add(sym)
            exposure += qty * ask
            n_lab += 1
            per_strategy[name] = per_strategy.get(name, 0) + 1
            bought = bought or not dry_run
    if bought:   # put the protective stop on right away, not on the next pass
        time.sleep(3)
        ensure_stops(api, C)


# ---- Stock lab strategies (run inside the 2-minute stock `tick`)
#
# Entries go through trader.enter (bracket orders, news filter, PDT, 200% gross exposure and 4% daily
# loss hard limits) with kind "lab_<strategy>", so the client id is agent-lab_<strategy>-<SYM>-<ts> and
# the stock flatten at ~3:48 PM ET closes lab positions with everything else. One owner per symbol per
# day: enter() skips any symbol already held or traded today. Fills are written to the lab journal by
# `record_stock_fills` from the after-close review-data step.

STOCK_KIND = "lab_"
STOCK_PREFIX = f"{config.CLIENT_ORDER_PREFIX}{STOCK_KIND}"


def stock_strategy_of(coid):
    coid = str(coid or "")
    if not coid.startswith(STOCK_PREFIX):
        return None
    return coid[len(STOCK_PREFIX):].rsplit("-", 2)[0]


def stock_live_bars(api, symbols, timeframe, now):
    """Closed regular-session bars per symbol: the lab's 5-minute cache, topped up from Alpaca."""
    import pandas as pd
    from lab import data as labdata
    from lab import stock_limits as SL
    out = {}
    floor = pd.Timestamp(now) - pd.Timedelta(days=60)
    cached = {}
    for sym in symbols:
        p = labdata.cache_path(sym, "stock")
        if p.exists():
            df = pd.read_csv(p)
            df["t"] = pd.to_datetime(df["t"], utc=True)
            cached[sym] = df.set_index("t")[["o", "h", "l", "c", "v"]].astype(float)
            cached[sym] = cached[sym][cached[sym].index >= floor]
    starts = [df.index.max() for df in cached.values() if len(df)]
    start = max(min(starts) if starts else floor, pd.Timestamp(now) - pd.Timedelta(days=5))
    recent = api.bars(list(symbols), "5Min", start.strftime("%Y-%m-%dT%H:%M:%SZ"))
    mins = SL.STOCK_TIMEFRAMES[timeframe]
    for sym in symbols:
        new = labdata._frame([{k: b[k] for k in ("t", "o", "h", "l", "c", "v")} for b in recent.get(sym, [])])
        df = cached.get(sym)
        df = pd.concat([df, new]) if df is not None and len(df) else new
        df = df[~df.index.duplicated(keep="last")].sort_index()
        df = labdata.prepare(df, timeframe, "stock")
        out[sym] = df[df.index + pd.Timedelta(minutes=mins) <= pd.Timestamp(now)]
    return out


def stock_entry_signal(s, df, now, fresh_min=6):
    import pandas as pd
    from lab import engine, stock_limits as SL
    if df is None or len(df) < 3:
        return None
    t = df.index[-1]
    closed = t + pd.Timedelta(minutes=SL.STOCK_TIMEFRAMES[s.timeframe])
    if pd.Timestamp(now) - closed > pd.Timedelta(minutes=fresh_min):
        return None
    loc = closed.tz_convert("America/New_York")
    hm = loc.hour * 60 + loc.minute
    if not (SL.ENTRY_START[0] * 60 + SL.ENTRY_START[1] <= hm < SL.ENTRY_END[0] * 60 + SL.ENTRY_END[1]):
        return None
    if loc.date() != pd.Timestamp(now).tz_convert("America/New_York").date():
        return None
    if not engine.signals(s, df)[-1]:
        return None
    return t.isoformat(), f"{s.name} {s.side} signal on the {s.timeframe} bar closing {loc:%H:%M} ET", float(df["c"].iloc[-1])


def stock_tick(api, clock, dry_run=False, now=None, bars_fn=None):
    """Time stops for lab-owned stocks, then entries for every allocated stock strategy."""
    from lab import stock_limits as SL
    from . import risk, trader
    now = now or _now()
    if not clock.get("is_open") or risk.should_flatten(clock):
        return
    alloc = load_allocations() or {}
    allowed = {k: v for k, v in alloc.get("strategies", {}).items() if v.get("asset") == "stock"}
    todays = trader._todays_agent_orders(api)
    lab_orders = [o for o in todays if str(o.get("client_order_id", "")).startswith(STOCK_PREFIX)]
    held = {p["symbol"]: p for p in api.positions() if not trader._is_crypto(p)}

    # 1. Time stops (the bracket handles stop and target; the flatten handles the close).
    for o in lab_orders:
        name, sym = stock_strategy_of(o["client_order_id"]), o["symbol"]
        if sym not in held or not o.get("filled_at"):
            continue
        s, err = _load(name, None)
        hold = timedelta(minutes=int(s.max_hold_bars) * SL.STOCK_TIMEFRAMES[s.timeframe]) if s else timedelta(0)
        why = None if s and name in allowed else f"strategy {err or 'no longer allocated'}"
        if not why and now - crypto._ts(o["filled_at"]) >= hold:
            why = f"time stop after {hold}"
        if not why:
            continue
        if not dry_run:
            for leg in o.get("legs") or []:
                if leg["status"] in ("new", "accepted", "held", "pending_new"):
                    try:
                        api.cancel_order(leg["id"])
                    except RuntimeError:
                        pass
            try:
                api.close_position(sym)
            except RuntimeError as e:
                print(f"[lab] close {sym} failed: {e}")
                continue
        held.pop(sym, None)
        journal({"strategy": name, "symbol": sym, "asset": "stock", "action": "close", "result": why, "dry_run": dry_run})

    # 2. Entries.
    ok, _ = risk.entries_allowed(clock, config.P)
    if not allowed or not ok or not config.P.get("lab_orders_enabled", True):
        return
    entries = len(lab_orders)
    open_by = {}
    for o in lab_orders:
        if o["symbol"] in held:
            n = stock_strategy_of(o["client_order_id"])
            open_by[n] = open_by.get(n, 0) + 1
    rows = all_rows()
    acted = {(r.get("strategy"), r.get("symbol"), r.get("bar")) for r in rows if r.get("bar") and r.get("asset") == "stock"}
    bars_fn = bars_fn or (lambda syms, tf: stock_live_bars(api, syms, tf, now))
    for name, a in sorted(allowed.items(), key=lambda kv: -kv[1].get("cap_pct", 0)):
        s, err = _load(name, a.get("hash"))
        if s is None:
            continue
        bars = bars_fn(list(s.symbols), s.timeframe)
        for sym in s.symbols:
            if entries >= SL.STOCK_LAB_MAX_ENTRIES_PER_DAY or open_by.get(name, 0) >= SL.STOCK_POSITIONS_PER_STRATEGY:
                break
            sig = stock_entry_signal(s, bars.get(sym), now)
            if not sig or (name, sym, sig[0]) in acted:
                continue
            bar, why, price = sig
            acted.add((name, sym, bar))
            P = {**config.P, "position_pct": float(a["cap_pct"]) / SL.STOCK_POSITIONS_PER_STRATEGY,
                 # room next to the sleeve, but never past the tuning BOUNDS
                 "max_positions": min(int(config.P["max_positions"]) + SL.STOCK_POSITIONS_PER_STRATEGY * 2,
                                      config.BOUNDS["max_positions"][1]),
                 "max_entries_per_day": min(int(config.P["max_entries_per_day"]) + SL.STOCK_LAB_MAX_ENTRIES_PER_DAY,
                                            config.BOUNDS["max_entries_per_day"][1]),
                 "allow_shorts": True}
            e = trader.enter(api, symbol=sym, side="buy" if s.side == "long" else "short", price=price,
                             kind=f"{STOCK_KIND}{name}", signal_text=why, stop_pct=s.stop_pct, tp_pct=s.tp_pct,
                             dry_run=dry_run, P=P)
            journal({"strategy": name, "stage": a.get("stage"), "asset": "stock", "symbol": sym, "action": "buy" if s.side == "long" else "short",
                     "bar": bar, "signal": why, "result": e.get("result"), "qty": e.get("qty"), "price": e.get("price"),
                     "client_order_id": e.get("client_order_id"), "dry_run": dry_run})
            if e.get("result") in ("submitted", "would enter"):
                entries += 1
                open_by[name] = open_by.get(name, 0) + 1


def record_stock_fills(trades, equity):
    """Called by review-data after the close: write each finished lab stock trade to the lab journal once."""
    rows = all_rows()
    seen = {r.get("order_id") for r in rows if r.get("action") == "exit"}
    n = 0
    for t in trades:
        if not str(t.get("kind") or "").startswith(STOCK_KIND) or t.get("pl") is None or t.get("order_id") in seen:
            continue
        name = t["kind"][len(STOCK_KIND):]
        notional = float(t["entry"]) * float(t["qty"])
        journal({"strategy": name, "asset": "stock", "symbol": t["symbol"], "action": "exit", "side": t["side"],
                 "qty": t["qty"], "entry": t["entry"], "price": t["exit"], "pl": t["pl"],
                 "ret": round(t["pl"] / notional, 6) if notional else 0.0, "result": t["exit_reason"],
                 "opened_at": t["entry_at"], "order_id": t.get("order_id"), "equity": equity})
        n += 1
    return n
