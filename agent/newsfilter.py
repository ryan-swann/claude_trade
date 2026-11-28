"""Low-risk uses of the news feed for both stocks and crypto.

1. Filter: skip an entry when there is fresh bad news (longs) or takeover news (shorts).
2. Exit: close a held position when bad news breaks after we entered.
3. Explain: attach the recent headlines to each trade's journal entry for the recap.

The keyword rules are deliberately simple and pure so they are easy to test. A false positive
only costs a missed trade.
"""
import re
from datetime import datetime, timedelta, timezone

# Bad for a long: fraud, hacks, legal trouble, dilution, misses, halts.
BAD = re.compile(
    r"\bhack(ed|s)?\b|exploit|breach|stolen|drain(ed)?\b|rug ?pull|insolven|bankrupt|chapter 11|"
    r"withdrawals? (halt|paus|suspend)|halts? (trading|withdrawals)|trading halt|delist|"
    r"sec (sues|charges|lawsuit)|charged with|indict|fraud|class action|lawsuit|probe|investigat|"
    r"subpoena|recall|restat|going concern|misses|missed estimates|cuts? (guidance|outlook|forecast)|"
    r"lowers? (guidance|outlook|forecast)|guidance cut|downgrade|offering|dilut|resigns?|steps down|"
    r"outage|depeg|insolvency",
    re.I)
# Words that turn a "bad" keyword into good or neutral news ("lawsuit dismissed").
BENIGN = re.compile(r"dismiss|drops? (lawsuit|probe|case|charges)|settle|resolv|cleared|wins?\b|"
                    r"ends? (probe|investigation)|closes? (probe|investigation)|acquitt", re.I)
# Takeover news: never short into it.
TAKEOVER = re.compile(r"to be acquired|to acquire|acquisition of|buyout|takeover|merger agreement|"
                      r"agrees? to buy|definitive agreement|tender offer|go(ing)? private", re.I)


def classify(text):
    """Return "bad", "takeover", or None for one headline (+ summary)."""
    text = text or ""
    if TAKEOVER.search(text):
        return "takeover"
    if BAD.search(text) and not BENIGN.search(text):
        return "bad"
    return None


def _created(item):
    try:
        t = datetime.fromisoformat(str(item.get("created_at")).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def blocking_news(side, items, *, since=None, exclude_headline=None):
    """First headline that should block (or exit) a trade on this side, else None.

    side: "buy"/"long" or "short". items: Alpaca news dicts. since: only count items newer than this.
    exclude_headline: the catalyst Claude already judged (a news entry's own headline).
    """
    want = "takeover" if side == "short" else "bad"
    for n in items:
        h = n.get("headline") or ""
        if exclude_headline and h == exclude_headline:
            continue
        t = _created(n)
        if since and (t is None or t < since):
            continue
        if classify(f"{h} {n.get('summary') or ''}") == want:
            return n
    return None


def headline_rows(items, limit=3):
    """Compact headlines for the journal and the daily recap, newest first."""
    rows = sorted(items, key=lambda n: str(n.get("created_at")), reverse=True)[:limit]
    return [{"time": n.get("created_at"), "headline": n.get("headline"), "url": n.get("url"),
             "flag": classify(f"{n.get('headline') or ''} {n.get('summary') or ''}")} for n in rows]


def symbol_news(api, symbols, hours=12, limit=50):
    """Recent Alpaca news for the given symbols. Never raises: news must not block trading."""
    if not symbols:
        return []
    start = (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        return api.data("/v1beta1/news", params={"symbols": ",".join(symbols), "start": start,
                                                 "limit": limit, "sort": "desc"}).get("news", [])
    except Exception as e:
        print(f"news lookup failed: {e}")
        return []
