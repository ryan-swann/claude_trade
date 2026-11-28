"""Crypto news for the crypto sleeve: collect, tag by coin, and have Claude Haiku score new items.

Alpaca's news feed covers crypto only indirectly today: items are not tagged with coin pairs
(BTCUSD/ETHUSD queries return nothing since Oct 2026), so we read the general feed plus
crypto-linked stocks and tag coins from the headline text. If Alpaca starts tagging pairs again,
those tags are used too.

Claude only scores news. It writes calls to `crypto_sentiment.json`; `crypto.py` decides trades.
"""
import json
import re
import subprocess
from datetime import datetime, timedelta, timezone

from . import config
from .crypto import ET, SENTIMENT_FILE, crypto_params, quotes

PROMPT_FILE = config.ROOT / "CRYPTO_NEWS_PROMPT.md"
CACHE_FILE = config.RUNS_DIR / "crypto-news.json"
STATE_FILE = config.RUNS_DIR / "crypto-news-state.json"

COIN_WORDS = {
    "BTC": r"bitcoin|\bbtc\b",
    "ETH": r"ethereum|\bether\b|\beth\b",
    "SOL": r"solana|\bsol\b",
    "XRP": r"\bxrp\b|ripple",
    "DOGE": r"dogecoin|\bdoge\b",
    "LINK": r"chainlink",
    "AVAX": r"avalanche|\bavax\b",
    "LTC": r"litecoin|\bltc\b",
}
# Stocks and ETFs whose news is usually about a coin.
PROXIES = {"IBIT": "BTC", "FBTC": "BTC", "GBTC": "BTC", "BITO": "BTC", "MSTR": "BTC", "MARA": "BTC",
           "RIOT": "BTC", "ETHA": "ETH", "BMNR": "ETH", "COIN": None, "HOOD": None}
CRYPTO_WORDS = re.compile(r"crypto|stablecoin|blockchain|\bdefi\b|digital asset|" +
                          "|".join(COIN_WORDS.values()), re.I)


def named_coins(item, coins):
    """Coins the headline text itself names (stronger than a proxy-stock tag)."""
    text = f"{item.get('headline') or ''} {item.get('summary') or ''}"
    return sorted(c for c in coins if c in COIN_WORDS and re.search(COIN_WORDS[c], text, re.I))


def tag_coins(item, coins):
    """Which of our coins an Alpaca news item is about."""
    text = f"{item.get('headline') or ''} {item.get('summary') or ''}"
    out = set()
    for s in item.get("symbols") or []:
        s = s.upper().replace("/", "")
        if s.endswith("USD") and s[:-3] in coins:
            out.add(s[:-3])
        if PROXIES.get(s) in coins:
            out.add(PROXIES[s])
    for c in coins:
        if c in COIN_WORDS and re.search(COIN_WORDS[c], text, re.I):
            out.add(c)
    return sorted(out)


def is_crypto(item):
    syms = {s.upper().replace("/", "") for s in item.get("symbols") or []}
    return bool(syms & set(PROXIES)) or any(s.endswith("USD") and len(s) <= 8 for s in syms) or \
        bool(CRYPTO_WORDS.search(f"{item.get('headline') or ''} {item.get('summary') or ''}"))


def parse_calls(text):
    m = re.search(r"\[.*\]", text or "", re.S)
    if not m:
        return []
    try:
        calls = json.loads(m.group(0))
    except json.JSONDecodeError:
        return []
    return [c for c in calls if isinstance(c, dict) and c.get("bias") in ("long", "avoid") and c.get("coin")]


def _load(path, default):
    try:
        return json.loads(path.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def fetch(api, start, coins):
    """General feed + proxy symbols + coin pairs since start."""
    raw = []
    queries = [{}, {"symbols": ",".join(list(PROXIES) + [f"{c}USD" for c in coins])}]
    for extra in queries:
        token = None
        for _ in range(4):
            params = {"start": start, "limit": 50, "sort": "desc", **extra}
            if token:
                params["page_token"] = token
            try:
                res = api.data("/v1beta1/news", params=params)
            except RuntimeError as e:
                print(f"crypto news fetch failed: {e}")
                break
            raw.extend(res.get("news", []))
            token = res.get("next_page_token")
            if not token:
                break
    return raw


def ask_claude(items, model="claude-haiku-5-5", timeout=90):
    try:
        out = subprocess.run(["claude", "-p", json.dumps(items, separators=(",", ":")), "--model", model,
                              "--system-prompt", PROMPT_FILE.read_text(), "--output-format", "text"],
                             capture_output=True, text=True, timeout=timeout)
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        print(f"claude call failed: {e}")
        return []
    return parse_calls(out.stdout)


def update(api, dry_run=False, now=None):
    """Refresh the news cache; score new coin items with Claude; write crypto_sentiment.json."""
    now = now or datetime.now(timezone.utc)
    C = crypto_params()
    coins = [s.split("/")[0] for s in C["crypto_symbols"]]
    state = _load(STATE_FILE, {})
    day = now.astimezone(ET).date().isoformat()
    if state.get("day") != day:
        state.update(day=day, calls=0)
    last = state.get("last") or _iso(now - timedelta(hours=6))
    start = min(last, _iso(now - timedelta(minutes=30)))  # small overlap: late-indexed items
    cache = [n for n in _load(CACHE_FILE, {}).get("items", [])
             if n.get("created_at", "") >= _iso(now - timedelta(hours=24))]
    seen = {n["id"] for n in cache}
    new = []
    for n in fetch(api, start, coins):
        if n.get("id") in seen or not is_crypto(n):
            continue
        seen.add(n.get("id"))
        row = {"id": n.get("id"), "created_at": n.get("created_at"), "headline": n.get("headline"),
               "summary": (n.get("summary") or "")[:400], "url": n.get("url"), "symbols": n.get("symbols"),
               "coins": tag_coins(n, coins), "named": named_coins(n, coins)}
        cache.append(row)
        new.append(row)
    config.RUNS_DIR.mkdir(exist_ok=True)
    CACHE_FILE.write_text(json.dumps({"updated": now.isoformat(), "items": cache}, indent=1))
    state["last"] = _iso(now)

    if new and state["calls"] < C["crypto_max_llm_calls"] and not dry_run:
        items = [{"id": str(n["id"]), "coins": n["coins"], "headline": n["headline"], "summary": n["summary"],
                  "created_at": n["created_at"]} for n in new[:25]]
        calls = ask_claude(items)
        state["calls"] += 1
        write_calls(api, calls, {str(n["id"]): n for n in new}, coins, now)
    STATE_FILE.write_text(json.dumps(state))
    print(f"[crypto news] {len(new)} new items, {state['calls']} Claude calls today")
    return new


def write_calls(api, calls, by_id, coins, now):
    data = _load(SENTIMENT_FILE, {})
    live = {c: v for c, v in (data.get("coins") or {}).items() if v.get("expires", "") > now.isoformat()}
    syms = [f"{c}/USD" for c in coins]
    try:
        q = quotes(api, syms)
    except RuntimeError:
        q = {}
    for c in calls:
        cn = str(c["coin"]).upper()
        item = by_id.get(str(c.get("id")), {})
        _log({"coin": cn, "bias": c["bias"], "score": c.get("score"), "reason": c.get("reason"),
              "headline": item.get("headline"), "created_at": item.get("created_at")})
        if cn not in coins or float(c.get("score") or 0) < 0.6:
            continue
        bid, ask = q.get(f"{cn}/USD") or (0, 0)
        live[cn] = {"bias": c["bias"], "score": c.get("score"), "reason": c.get("reason"),
                    "headline": item.get("headline"), "source": item.get("url"),
                    "price_at_call": (bid + ask) / 2 if bid and ask else None,
                    "called_at": now.isoformat(), "expires": (now + timedelta(hours=6)).isoformat()}
    SENTIMENT_FILE.write_text(json.dumps({"updated": now.isoformat(), "coins": live}, indent=2))


def _log(row):
    config.JOURNAL_DIR.mkdir(exist_ok=True)
    day = datetime.now(ET).date().isoformat()
    with open(config.JOURNAL_DIR / f"{day}-crypto-news.jsonl", "a") as f:
        f.write(json.dumps({"seen_at": datetime.now(timezone.utc).isoformat(), **row}) + "\n")
