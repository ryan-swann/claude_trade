"""Crypto sleeve: long-only momentum on a few major coins, 24/7, capped at 10% of equity.

Runs as `python -m agent crypto-tick` every 5 minutes, all day, every day. Paper only: every order
goes through the same paper-locked `Alpaca` client as the stock side.

Alpaca crypto facts this module is built around (checked against Alpaca's docs, Nov 2026):
- Long only. Crypto cannot be shorted or bought on margin; buys use non_marginable_buying_power.
- Orders: market, limit and stop_limit, time_in_force gtc or ioc. No bracket orders, so the code
  places its own resting stop and manages the target and time stop itself.
- Fees: tier 1 (under $100k 30-day volume) is 0.15% maker / 0.25% taker. Our entries and exits
  cross the spread, so we budget the taker fee on both sides (0.50% round trip) and refuse targets
  that would not clear fees with room to spare.
- Alpaca's news feed does not currently tag coin pairs (no BTCUSD-tagged items since Oct 2026), so
  crypto news comes from coin keywords in the general feed and from crypto-linked stocks
  (COIN, MSTR, IBIT, ...). See `crypto_news.py`.
"""
import json
import math
import re
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from . import config
from .newsfilter import blocking_news, headline_rows

ET = ZoneInfo(config.TZ)

# ---- Hard limits for the crypto sleeve (not tunable; the reviewer must not edit these).
MAX_ALLOC_PCT = 0.10          # all crypto positions together at most 10% of account equity
MAX_DAILY_LOSS_PCT = 0.01     # no new crypto entries once crypto is down 1% of equity today (10% of the sleeve)
TAKER_FEE = 0.0025            # Alpaca tier-1 taker fee per side
MIN_TP_FEE_MULT = 3.0         # target must be at least 3x the round-trip fee
MAX_ORDER_NOTIONAL = 200000   # Alpaca per-order cap
CLIENT_PREFIX = f"{config.CLIENT_ORDER_PREFIX}crypto-"

# Tunable crypto parameters (params.json "crypto_*" keys) are clamped to these (min, max).
CRYPTO_BOUNDS = {
    "crypto_position_pct": (0.01, 0.05),
    "crypto_max_positions": (1, 3),
    "crypto_max_entries_per_day": (1, 8),
    "crypto_stop_pct": (0.01, 0.06),
    "crypto_tp_pct": (0.015, 0.15),
    "crypto_max_hold_hours": (1, 72),
    "crypto_breakout_bars": (8, 96),
    "crypto_min_vol_mult": (1.0, 5.0),
    "crypto_ema_bars": (20, 200),
    "crypto_news_min_score": (0.5, 0.95),
    "crypto_news_confirm_pct": (0.0, 0.03),
    "crypto_max_spread_pct": (0.0005, 0.01),
    "crypto_cooldown_hours": (0, 24),
    "crypto_max_llm_calls": (0, 200),
}
DEFAULTS = {
    "crypto_enabled": True,
    "crypto_symbols": ["BTC/USD", "ETH/USD", "SOL/USD", "XRP/USD", "DOGE/USD", "LINK/USD", "AVAX/USD", "LTC/USD"],
    "crypto_position_pct": 0.05,
    "crypto_max_positions": 2,
    "crypto_max_entries_per_day": 6,
    "crypto_stop_pct": 0.025,
    "crypto_tp_pct": 0.05,
    "crypto_max_hold_hours": 24,
    "crypto_breakout_bars": 24,      # 15-minute bars: a 6-hour high
    "crypto_min_vol_mult": 1.5,
    "crypto_ema_bars": 96,           # 15-minute bars: a 24-hour trend filter
    "crypto_news_min_score": 0.7,
    "crypto_news_confirm_pct": 0.005,
    "crypto_max_spread_pct": 0.003,
    "crypto_cooldown_hours": 4,
    "crypto_max_llm_calls": 96,
}

STATUS_FILE = config.ROOT / "crypto_status.json"
SENTIMENT_FILE = config.ROOT / "crypto_sentiment.json"


def crypto_params(P=None):
    P = P if P is not None else config.P
    out = {}
    for k, v in DEFAULTS.items():
        raw = P.get(k, v)
        if k in CRYPTO_BOUNDS:
            lo, hi = CRYPTO_BOUNDS[k]
            raw = type(lo)(min(max(raw, lo), hi)) if isinstance(lo, int) else min(max(float(raw), lo), hi)
        out[k] = raw
    # Hard floor: the target must clear fees with room to spare.
    out["crypto_tp_pct"] = max(out["crypto_tp_pct"], MIN_TP_FEE_MULT * 2 * TAKER_FEE)
    out["crypto_symbols"] = [s for s in out["crypto_symbols"] if re.fullmatch(r"[A-Z]{2,6}/USD", str(s))]
    return out


def pair(sym):
    """Positions report "BTCUSD"; orders and data use "BTC/USD"."""
    sym = str(sym).upper()
    return sym if "/" in sym else f"{sym[:-3]}/USD"


def flat(sym):
    return str(sym).replace("/", "").upper()


def coin(sym):
    return pair(sym).split("/")[0]


def is_crypto_position(p):
    return p.get("asset_class") == "crypto"


def _today_et():
    return datetime.now(ET).date().isoformat()


def journal(entry):
    config.JOURNAL_DIR.mkdir(exist_ok=True)
    with open(config.JOURNAL_DIR / f"{_today_et()}-crypto.jsonl", "a") as f:
        f.write(json.dumps({"time": datetime.now(timezone.utc).isoformat(), **entry}) + "\n")


def journal_rows(day=None):
    path = config.JOURNAL_DIR / f"{day or _today_et()}-crypto.jsonl"
    if not path.exists():
        return []
    rows = []
    for line in path.read_text().splitlines():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return rows


# ---- Pure signal and risk logic (tested)

def ema(values, n):
    if not values:
        return None
    k = 2 / (n + 1)
    e = values[0]
    for v in values[1:]:
        e = v * k + e * (1 - k)
    return e


def features(bars, C):
    """bars: 15-minute bars oldest first [{o,h,l,c,v}]."""
    n = C["crypto_breakout_bars"]
    if len(bars) < max(n + 2, 30):
        return None
    closes = [b["c"] for b in bars]
    prior = bars[-(n + 1):-1]
    vols = [b["v"] for b in bars[-(n + 1):-1]]
    avg_v = sum(vols) / len(vols) if vols else 0
    last = closes[-1]
    return {"last": last, "prior_high": max(b["h"] for b in prior), "ema": ema(closes, C["crypto_ema_bars"]),
            "vol_mult": (bars[-1]["v"] + bars[-2]["v"]) / 2 / avg_v if avg_v else 0.0,
            "mom_4h": (last - closes[-17]) / closes[-17] if len(closes) > 17 and closes[-17] else 0.0}


def signal(f, C, news=None):
    """Return (enter: bool, score, why). Long only.

    Two ways in, both need the trend filter (price above the 24h EMA):
    - breakout: close above the prior 6h high on 1.5x volume.
    - news: a fresh Claude "long" call >= crypto_news_min_score, with price up at least
      crypto_news_confirm_pct since the headline.
    A fresh "avoid" call always blocks.
    """
    if not f:
        return False, 0.0, "not enough bars"
    if news and news.get("bias") == "avoid":
        return False, 0.0, f"bad news: {news.get('reason')}"
    if f["ema"] is None or f["last"] <= f["ema"]:
        return False, 0.0, "below 24h EMA"
    news_ok = bool(news and news.get("bias") == "long" and float(news.get("score") or 0) >= C["crypto_news_min_score"])
    if news_ok:
        ref = float(news.get("price_at_call") or 0)
        move = (f["last"] - ref) / ref if ref else None
        if move is not None and move >= C["crypto_news_confirm_pct"]:
            return True, 2.0 + float(news["score"]) + f["vol_mult"] * 0.1, \
                f"news long ({news['score']}): {news.get('reason')}; +{move:.2%} since call"
    if f["last"] > f["prior_high"] and f["vol_mult"] >= C["crypto_min_vol_mult"]:
        score = f["vol_mult"] * (1 + max(f["mom_4h"], 0) * 10) + (0.5 if news_ok else 0)
        return True, score, (f"breakout above {C['crypto_breakout_bars']}-bar high, vol {f['vol_mult']:.1f}x, "
                             f"4h {f['mom_4h']:+.2%}" + (", news long" if news_ok else ""))
    return False, 0.0, "no breakout"


def crypto_day_pl(rows, positions):
    """Realized crypto P/L logged today plus unrealized on held coins (fees included)."""
    realized = sum(float(r.get("pl") or 0) for r in rows if r.get("action") in ("exit", "flatten") and not r.get("dry_run"))
    unreal = sum(float(p.get("unrealized_pl") or 0) for p in positions if is_crypto_position(p))
    return realized + unreal


def size_crypto(*, account, positions, entries_today, price, C, day_pl, lab_owned=()):
    """Return (qty, reason). qty == 0 means rejected.

    Lab-owned coins (agent/lab_trader.py) don't use up the sleeve's position slots, but their value
    counts toward the 10% crypto cap like everything else.
    """
    equity = float(account["equity"])
    cash_bp = float(account.get("non_marginable_buying_power") or account.get("cash") or 0)
    held = [p for p in positions if is_crypto_position(p)]
    exposure = sum(abs(float(p.get("market_value") or 0)) for p in held)
    if not C["crypto_enabled"]:
        return 0, "crypto disabled"
    if len([p for p in held if pair(p["symbol"]) not in lab_owned]) >= C["crypto_max_positions"]:
        return 0, "max crypto positions reached"
    if entries_today >= C["crypto_max_entries_per_day"]:
        return 0, "daily crypto entry limit reached"
    if equity and day_pl / equity <= -MAX_DAILY_LOSS_PCT:
        return 0, "crypto daily loss limit hit"
    if not price or price <= 0:
        return 0, "no price"
    budget = min(equity * C["crypto_position_pct"], equity * MAX_ALLOC_PCT - exposure,
                 cash_bp * 0.98, MAX_ORDER_NOTIONAL)
    budget /= (1 + TAKER_FEE)  # leave room for the fee
    if budget < 10:
        return 0, "no room under the 10% crypto cap / buying power"
    qty = math.floor(budget / price * 1e6) / 1e6
    return (qty, "ok") if qty > 0 else (0, "size rounds to zero")


def exit_reason(*, price, entry, opened_at, now, C, news=None):
    """Why a held coin should be sold now, or None."""
    if news and news.get("bias") == "avoid":
        return f"bad news: {news.get('reason')}"
    if price >= entry * (1 + C["crypto_tp_pct"]):
        return "target"
    if price <= entry * (1 - C["crypto_stop_pct"]):
        return "stop (code)"
    if opened_at and (now - opened_at) >= timedelta(hours=C["crypto_max_hold_hours"]):
        return f"time stop after {C['crypto_max_hold_hours']}h"
    return None


def net_pl(entry, exit_px, qty):
    """P/L after the taker fee on both sides."""
    return (exit_px - entry) * qty - TAKER_FEE * (entry + exit_px) * qty


# ---- Crypto news calls from Claude (written by crypto_news.py)

def load_news_calls(now=None):
    """{"BTC": {"bias": "long"|"avoid", "score", "reason", "headline", "price_at_call", "expires"}}."""
    now = now or datetime.now(timezone.utc)
    try:
        data = json.loads(SENTIMENT_FILE.read_text()).get("coins", {})
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
    out = {}
    for c, v in data.items():
        try:
            if datetime.fromisoformat(v["expires"].replace("Z", "+00:00")) > now and v.get("bias") in ("long", "avoid"):
                out[c.upper()] = v
        except (KeyError, ValueError, AttributeError):
            continue
    return out


# ---- Alpaca I/O

def bars(api, symbols, start):
    out, token = {}, None
    while True:
        params = {"symbols": ",".join(symbols), "timeframe": "15Min", "start": start, "limit": 10000}
        if token:
            params["page_token"] = token
        res = api.data("/v1beta3/crypto/us/bars", params=params)
        for s, bs in (res.get("bars") or {}).items():
            out.setdefault(s, []).extend(bs)
        token = res.get("next_page_token")
        if not token:
            return out


def quotes(api, symbols):
    res = api.data("/v1beta3/crypto/us/latest/quotes", params={"symbols": ",".join(symbols)})
    return {s: (float(q.get("bp") or 0), float(q.get("ap") or 0)) for s, q in (res.get("quotes") or {}).items()}


def agent_orders(api, days=4):
    after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return [o for o in api.orders(status="all", after=after)
            if str(o.get("client_order_id", "")).startswith(CLIENT_PREFIX)]


def _open_agent_orders(api):
    return [o for o in api.orders(status="open") if str(o.get("client_order_id", "")).startswith(CLIENT_PREFIX)]


def _ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


def coin_headlines(news_cache, c, hours=12):
    """Headlines behind a coin trade, from the crypto news cache (see crypto_news.py)."""
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    items = [n for n in news_cache if c in (n.get("coins") or []) and (_ts(n.get("created_at") or "") or since) >= since]
    return headline_rows(items)


def load_news_cache():
    try:
        return json.loads((config.RUNS_DIR / "crypto-news.json").read_text()).get("items", [])
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _sell(api, sym, qty, reason, *, entry, price, opened_at, dry_run, news_cache):
    """Cancel the resting stop, then market-sell. Journals the exit with net P/L after fees."""
    if not dry_run:
        for o in api.orders(status="open"):
            if pair(o.get("symbol")) == pair(sym) and str(o.get("client_order_id", "")).startswith(CLIENT_PREFIX):
                try:
                    api.cancel_order(o["id"])
                except RuntimeError:
                    pass
        coid = f"{CLIENT_PREFIX}exit-{flat(sym)}-{int(datetime.now().timestamp())}"
        for attempt in range(4):  # the canceled stop can hold the coins for a moment
            try:
                api.submit_order(symbol=pair(sym), qty=str(qty), side="sell", type="market",
                                 time_in_force="gtc", client_order_id=coid)
                break
            except RuntimeError as e:
                if attempt == 3:
                    journal({"symbol": pair(sym), "action": "exit", "result": f"error: {str(e)[:200]}"})
                    return
                time.sleep(1.5)
    pl = net_pl(entry, price, float(qty))
    journal({"symbol": pair(sym), "action": "exit", "qty": qty, "entry": entry, "price": price,
             "pl": round(pl, 2), "result": reason, "opened_at": opened_at.isoformat() if opened_at else None,
             "headlines": coin_headlines(news_cache, coin(sym)), "dry_run": dry_run})
    print(f"[crypto] sell {pair(sym)} x{qty} @~{price}: {reason}, net {pl:+.2f}")


def reconcile_stops(api, orders, rows):
    """Journal exits done by Alpaca itself (a resting stop filled), so P/L and the recap see them."""
    logged = {r.get("order_id") for r in rows if r.get("action") == "exit"}
    for o in orders:
        coid = str(o.get("client_order_id", ""))
        if not coid.startswith(f"{CLIENT_PREFIX}stop-") or o["status"] != "filled" or o["id"] in logged:
            continue
        if _ts(o["filled_at"]).astimezone(ET).date().isoformat() != _today_et():
            continue
        buys = [b for b in orders if pair(b["symbol"]) == pair(o["symbol"]) and b["side"] == "buy"
                and b.get("filled_at") and b["filled_at"] < o["filled_at"]]
        if not buys:
            continue
        entry = float(max(buys, key=lambda b: b["filled_at"])["filled_avg_price"])
        qty, px = float(o["filled_qty"]), float(o["filled_avg_price"])
        journal({"symbol": pair(o["symbol"]), "action": "exit", "qty": qty, "entry": entry, "price": px,
                 "pl": round(net_pl(entry, px, qty), 2), "result": "stop (resting order filled)",
                 "order_id": o["id"], "filled_at": o["filled_at"]})


def ensure_stops(api, C, positions, open_orders, dry_run=False):
    """Every held coin gets a resting GTC stop-limit sell at the stop price."""
    for p in positions:
        sym = pair(p["symbol"])
        if any(pair(o.get("symbol")) == sym and o.get("side") == "sell" for o in open_orders):
            continue
        entry, qty = float(p["avg_entry_price"]), p["qty"]
        stop = entry * (1 - C["crypto_stop_pct"])
        if not dry_run:
            try:
                api.submit_order(symbol=sym, qty=str(qty), side="sell", type="stop_limit",
                                 stop_price=_px(stop), limit_price=_px(stop * 0.99), time_in_force="gtc",
                                 client_order_id=f"{CLIENT_PREFIX}stop-{flat(sym)}-{int(datetime.now().timestamp())}")
            except RuntimeError as e:
                journal({"symbol": sym, "action": "stop", "result": f"error: {str(e)[:200]}"})
                continue
        journal({"symbol": sym, "action": "stop", "qty": qty, "stop": _px(stop), "result": "placed", "dry_run": dry_run})


def _px(x):
    """Price string with sensible precision for coins from $0.10 to $100k."""
    return f"{x:.2f}" if x >= 100 else f"{x:.4f}" if x >= 1 else f"{x:.6f}"


def write_status(api, account, positions, C, note=""):
    try:
        held = [p for p in positions if is_crypto_position(p)]
        eq = float(account["equity"])
        exposure = sum(abs(float(p.get("market_value") or 0)) for p in held)
        from . import lab_trader
        day_pl = crypto_day_pl(journal_rows(), positions) + lab_trader.realized_today()
        st = {"last_tick": datetime.now(timezone.utc).isoformat(), "equity": eq,
              "exposure": round(exposure, 2), "exposure_pct": round(exposure / eq, 4) if eq else 0,
              "cap_pct": MAX_ALLOC_PCT, "day_pl": round(day_pl, 2),
              "loss_limit_hit": bool(eq and day_pl / eq <= -MAX_DAILY_LOSS_PCT),
              "positions": [{k: p.get(k) for k in ("symbol", "qty", "avg_entry_price", "market_value", "unrealized_pl")}
                            for p in held], "note": note}
        STATUS_FILE.write_text(json.dumps(st, indent=2))
    except Exception as e:  # never let the heartbeat break trading
        print(f"crypto status write failed: {e}")


def tick(dry_run=False):
    from . import lab_trader
    from .alpaca import Alpaca
    from .trader import order_lock
    api = Alpaca()
    C = crypto_params()
    account = api.account()
    positions = api.positions()
    try:
        with order_lock():
            _tick(api, C, account, positions, dry_run)
            try:   # strategy-lab plugins (trial / paper / promoted); never lets a lab error stop the sleeve
                lab_trader.tick(api, C, dry_run)
            except Exception as e:
                print(f"[lab] tick failed: {type(e).__name__}: {e}")
                lab_trader.journal({"action": "error", "result": f"{type(e).__name__}: {str(e)[:300]}"})
    finally:
        write_status(api, api.account(), api.positions(), C)


def _tick(api, C, account, positions, dry_run):
    from . import lab_trader
    now = datetime.now(timezone.utc)
    held = [p for p in positions if is_crypto_position(p)]
    orders = agent_orders(api)
    lab_owned = lab_trader.lab_symbols(orders, held)   # managed by lab_trader, not by the sleeve
    open_orders = _open_agent_orders(api)
    calls = load_news_calls(now)
    news_cache = load_news_cache()
    syms = C["crypto_symbols"]
    start = (now - timedelta(hours=40)).strftime("%Y-%m-%dT%H:%M:%SZ")
    allbars = bars(api, sorted(set(syms) | {pair(p["symbol"]) for p in held}), start)
    q = quotes(api, sorted(set(syms) | {pair(p["symbol"]) for p in held}))

    reconcile_stops(api, orders, journal_rows())

    # 1. Exits: news, target, code-side stop, time stop.
    exited = set()
    for p in held:
        sym = pair(p["symbol"])
        if sym in lab_owned:
            continue
        bid = (q.get(sym) or (0, 0))[0] or float(p.get("current_price") or 0)
        buys = [o for o in orders if pair(o["symbol"]) == sym and o["side"] == "buy" and o.get("filled_at")]
        opened_at = _ts(max(o["filled_at"] for o in buys)) if buys else None
        entry = float(p["avg_entry_price"])
        # Exit on a confident Claude "avoid" call, or on a bad-news keyword in a headline that names
        # the coin itself (not just a crypto stock) since we bought.
        news = calls.get(coin(sym))
        if news and news.get("bias") == "avoid" and float(news.get("score") or 0) < C["crypto_news_min_score"]:
            news = None
        bad = blocking_news("buy", [n for n in news_cache if coin(sym) in (n.get("named") or [])],
                            since=opened_at or now - timedelta(hours=2))
        if bad and not (news and news.get("bias") == "long"):
            news = {"bias": "avoid", "reason": f"headline: {bad.get('headline')}"}
        why = exit_reason(price=bid, entry=entry, opened_at=opened_at, now=now, C=C, news=news)
        if why:
            exited.add(sym)
            _sell(api, sym, p["qty"], why, entry=entry, price=bid, opened_at=opened_at, dry_run=dry_run,
                  news_cache=news_cache)
    if held and not dry_run:
        positions = api.positions()
        held = [p for p in positions if is_crypto_position(p)]
        open_orders = _open_agent_orders(api)
    ensure_stops(api, C, [p for p in held if pair(p["symbol"]) not in lab_owned], open_orders, dry_run)

    # 2. Entries.
    rows = journal_rows()
    entries_today = sum(1 for r in rows if r.get("action") == "buy" and r.get("result") == "submitted")
    day_pl = crypto_day_pl(rows, positions) + lab_trader.realized_today()   # the loss limit covers lab fills too
    held_syms = {pair(p["symbol"]) for p in held}
    recent_exit = {}
    for o in orders:
        if o["side"] == "sell" and o.get("filled_at"):
            recent_exit[pair(o["symbol"])] = max(recent_exit.get(pair(o["symbol"]), now - timedelta(days=9)),
                                                 _ts(o["filled_at"]))
    scored = []
    for sym in syms:
        if sym in held_syms or sym in exited:
            continue
        if sym in recent_exit and now - recent_exit[sym] < timedelta(hours=C["crypto_cooldown_hours"]):
            continue
        f = features(allbars.get(sym, []), C)
        news = calls.get(coin(sym))
        bad = blocking_news("buy", [n for n in news_cache if coin(sym) in (n.get("coins") or [])],
                            since=now - timedelta(hours=6))
        if bad and not (news and news.get("bias") == "long"):
            news = {"bias": "avoid", "reason": f"headline: {bad.get('headline')}"}
        ok, score, why = signal(f, C, news)
        if ok:
            scored.append((score, sym, f, why, news))
    scored.sort(key=lambda x: x[0], reverse=True)
    bought = False
    for score, sym, f, why, news in scored:
        bid, ask = q.get(sym) or (0, 0)
        entry = {"symbol": sym, "action": "buy", "signal": f"{why}, score {score:.1f}",
                 "features": {k: (round(v, 6) if isinstance(v, float) else v) for k, v in f.items()},
                 "catalyst": news, "headlines": coin_headlines(news_cache, coin(sym)), "dry_run": dry_run}
        if not (bid > 0 and ask >= bid):
            entry["result"] = "skipped: no quote"
            _journal_once(entry, rows)
            continue
        spread = (ask - bid) / ((ask + bid) / 2)
        if spread > C["crypto_max_spread_pct"]:
            entry["result"] = "skipped: spread too wide"
            entry["spread_pct"] = round(spread, 5)
            _journal_once(entry, rows)
            continue
        qty, reason = size_crypto(account=account, positions=positions, entries_today=entries_today,
                                  price=ask, C=C, day_pl=day_pl, lab_owned=lab_owned)
        if not qty:
            entry["result"] = f"rejected: {reason}"
            _journal_once(entry, rows)
            if reason != "no price":
                break
            continue
        limit = ask * 1.001
        entry.update(qty=qty, price=ask, limit=_px(limit), spread_pct=round(spread, 5),
                     target=_px(ask * (1 + C["crypto_tp_pct"])), stop=_px(ask * (1 - C["crypto_stop_pct"])),
                     est_fees=round(2 * TAKER_FEE * ask * qty, 2))
        if dry_run:
            entry["result"] = "would enter"
        else:
            coid = f"{CLIENT_PREFIX}entry-{flat(sym)}-{int(datetime.now().timestamp())}"
            res = api.submit_order(symbol=sym, qty=str(qty), side="buy", type="limit", limit_price=_px(limit),
                                   time_in_force="ioc", client_order_id=coid)
            entry.update(result="submitted", order_id=res.get("id"), client_order_id=coid)
            entries_today += 1
            bought = True
        journal(entry)
        print(f"[crypto] buy {sym} x{qty} lmt {_px(limit)}: {entry['result']} ({why})")
        positions = positions + [{"asset_class": "crypto", "symbol": flat(sym), "market_value": qty * ask}]
    if bought and not dry_run:  # put the protective stop on right away, not on the next pass
        time.sleep(3)
        ensure_stops(api, C, [p for p in api.positions() if is_crypto_position(p)], _open_agent_orders(api))
    if not scored:
        print(f"[crypto] {len(syms)} coins, no signals")


def _journal_once(entry, rows, minutes=60):
    """Journal a skip/reject only once an hour per coin and reason (keeps the 5-minute loop quiet)."""
    cutoff = (datetime.now(timezone.utc) - timedelta(minutes=minutes)).isoformat()
    if any(r.get("symbol") == entry["symbol"] and r.get("result") == entry["result"] and r.get("time", "") >= cutoff
           for r in rows):
        return
    journal(entry)
    rows.append({**entry, "time": datetime.now(timezone.utc).isoformat()})


def flatten(api, reason="manual crypto flatten", dry_run=False):
    """Cancel crypto orders and sell every coin."""
    held = [p for p in api.positions() if is_crypto_position(p)]
    if not dry_run:
        for o in api.orders(status="open"):
            if "/" in str(o.get("symbol")) or o.get("asset_class") == "crypto":
                try:
                    api.cancel_order(o["id"])
                except RuntimeError:
                    pass
        for p in held:
            api.close_position(flat(p["symbol"]))
    for p in held:
        journal({"symbol": pair(p["symbol"]), "action": "flatten", "qty": p["qty"],
                 "pl": float(p.get("unrealized_pl") or 0), "result": reason, "dry_run": dry_run})
    print(f"crypto: flattened {len(held)} positions ({reason})")


def summarize(rows, positions, news_rows=()):
    """Plain numbers for the daily crypto recap line (pure, tested)."""
    exits = [r for r in rows if r.get("action") in ("exit", "flatten") and not r.get("dry_run") and "pl" in r]
    buys = [r for r in rows if r.get("action") == "buy" and r.get("result") == "submitted"]
    realized = sum(float(r["pl"]) for r in exits)
    held = [p for p in positions if is_crypto_position(p)]
    unreal = sum(float(p.get("unrealized_pl") or 0) for p in held)
    return {"entries": len(buys), "exits": len(exits), "wins": sum(1 for r in exits if float(r["pl"]) > 0),
            "losses": sum(1 for r in exits if float(r["pl"]) <= 0), "realized_pl": round(realized, 2),
            "unrealized_pl": round(unreal, 2), "day_pl": round(realized + unreal, 2),
            "est_fees": round(sum(float(r.get("est_fees") or 0) / 2 for r in buys) +
                              sum(TAKER_FEE * float(r.get("price") or 0) * float(r.get("qty") or 0) for r in exits), 2),
            "open": [{"symbol": p["symbol"], "unrealized_pl": float(p.get("unrealized_pl") or 0),
                      "market_value": float(p.get("market_value") or 0)} for p in held],
            "news_scored": len(news_rows),
            "news_calls": [{"coin": r.get("coin"), "bias": r.get("bias"), "score": r.get("score"),
                            "reason": r.get("reason")} for r in news_rows if float(r.get("score") or 0) >= 0.6][:10]}


def review(api=None):
    """Daily crypto report: journal/<date>-crypto.md + -crypto-results.json, for the recap and reviewer."""
    from .alpaca import Alpaca
    api = api or Alpaca()
    day = _today_et()
    rows = journal_rows(day)
    npath = config.JOURNAL_DIR / f"{day}-crypto-news.jsonl"
    news_rows = [json.loads(l) for l in npath.read_text().splitlines() if l.strip()] if npath.exists() else []
    positions = api.positions()
    eq = float(api.account()["equity"])
    s = summarize(rows, positions, news_rows)
    s.update(date=day, equity=eq, cap_pct=MAX_ALLOC_PCT, params=crypto_params())
    config.JOURNAL_DIR.mkdir(exist_ok=True)
    (config.JOURNAL_DIR / f"{day}-crypto-results.json").write_text(json.dumps({**s, "rows": rows}, indent=2))

    def t(ts):
        return _ts(ts).astimezone(ET).strftime("%H:%M") if ts else "?"
    lines = [f"# Crypto {day} (New York day)", "",
             f"Crypto P/L ${s['day_pl']:+,.2f} (realized ${s['realized_pl']:+,.2f} after est. fees, "
             f"unrealized ${s['unrealized_pl']:+,.2f}); {s['entries']} entries, {s['exits']} exits "
             f"({s['wins']}W/{s['losses']}L); est. fees ${s['est_fees']:,.2f}; "
             f"{len(s['open'])} coins held; {s['news_scored']} headlines scored", ""]
    for r in rows:
        if r.get("action") == "buy" and r.get("result") == "submitted":
            lines += [f"## {r['symbol']} buy {t(r['time'])} @ {r.get('price')} x{r.get('qty')}",
                      f"- Signal: {r.get('signal')}"]
        elif r.get("action") in ("exit", "flatten") and "pl" in r:
            lines += [f"## {r['symbol']} sell {t(r.get('filled_at') or r['time'])} @ {r.get('price')} "
                      f"net ${float(r['pl']):+,.2f} ({r.get('result')})"]
        else:
            continue
        for h in r.get("headlines") or []:
            lines.append(f"- News {t(h.get('time'))}: {h.get('headline')}" + (f" [{h['flag']}]" if h.get("flag") else ""))
        lines.append("")
    if s["news_calls"]:
        lines += ["## Claude news calls"] + [f"- {c['coin']} {c['bias']} ({c['score']}): {c['reason']}"
                                             for c in s["news_calls"]]
    (config.JOURNAL_DIR / f"{day}-crypto.md").write_text("\n".join(lines) + "\n")
    print(f"crypto review: day P/L ${s['day_pl']:+,.2f}, {s['entries']} entries, {s['exits']} exits")
