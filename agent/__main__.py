import argparse

p = argparse.ArgumentParser(prog="python -m agent")
sub = p.add_subparsers(dest="cmd", required=True)
t = sub.add_parser("tick", help="one intraday pass: flatten near close, else look for entries")
t.add_argument("--dry-run", action="store_true")
fl = sub.add_parser("flatten", help="cancel all orders and close all positions")
fl.add_argument("--dry-run", action="store_true")
n = sub.add_parser("news", help="fresh news and filings for the sentiment agent")
n.add_argument("--minutes", type=int, default=20)
w = sub.add_parser("newswatch", help="fast news path (long-running, market hours)")
w.add_argument("--dry-run", action="store_true")
sub.add_parser("premarket", help="collect overnight news and filings")
sub.add_parser("review-data", help="dump today's fills and P/L for the review")
c = sub.add_parser("crypto-tick", help="crypto sleeve: refresh crypto news, then one trading pass (24/7)")
c.add_argument("--dry-run", action="store_true")
cf = sub.add_parser("crypto-flatten", help="cancel crypto orders and sell all coins")
cf.add_argument("--dry-run", action="store_true")
sub.add_parser("crypto-review", help="write today's crypto report for the recap")
a = p.parse_args()

if a.cmd == "tick":
    from .trader import tick
    tick(a.dry_run)
elif a.cmd == "flatten":
    from .alpaca import Alpaca
    from .trader import flatten
    flatten(Alpaca(), "manual flatten", a.dry_run, include_crypto=True)
elif a.cmd == "news":
    from .news import fresh
    fresh(a.minutes)
elif a.cmd == "newswatch":
    from datetime import datetime
    from .alpaca import Alpaca
    from .newswatch import Watcher
    from .trader import ET
    if not Alpaca().clock().get("is_open") and datetime.now(ET).hour >= 12:
        raise SystemExit("market closed")
    Watcher(a.dry_run).run()
elif a.cmd == "premarket":
    from .premarket import premarket
    premarket()
elif a.cmd == "crypto-tick":
    from . import crypto
    from .alpaca import Alpaca
    try:
        from .crypto_news import update
        update(Alpaca(), a.dry_run)
    except Exception as e:  # news must never stop the risk checks and exits below
        print(f"crypto news update failed: {e}")
    crypto.tick(a.dry_run)
elif a.cmd == "crypto-flatten":
    from .alpaca import Alpaca
    from .crypto import flatten as cflat
    cflat(Alpaca(), "manual crypto flatten", a.dry_run)
elif a.cmd == "crypto-review":
    from .crypto import review
    review()
else:
    from .trader import review_data
    review_data()
