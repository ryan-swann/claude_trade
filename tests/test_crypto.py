import json
from datetime import datetime, timedelta, timezone

import pytest

from agent import config, crypto
from agent.crypto import (crypto_day_pl, crypto_params, exit_reason, features, net_pl, pair, flat,
                          signal, size_crypto, summarize)
from agent.crypto_news import is_crypto, parse_calls, tag_coins
from agent.newsfilter import blocking_news, classify, headline_rows
from agent.risk import size_entry

C = crypto_params({})
NOW = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)
ACCT = {"equity": "100000", "last_equity": "100000", "cash": "100000",
        "buying_power": "200000", "non_marginable_buying_power": "100000"}


def coinpos(sym="BTCUSD", mv=5000, upl=0):
    return {"symbol": sym, "asset_class": "crypto", "market_value": str(mv), "unrealized_pl": str(upl),
            "qty": "0.1", "avg_entry_price": "50000"}


# ---- params and symbols

def test_params_clamped_and_fee_floor():
    c = crypto_params({"crypto_position_pct": 0.5, "crypto_tp_pct": 0.001, "crypto_max_positions": 9,
                       "crypto_symbols": ["BTC/USD", "rm -rf", "ETHUSD"]})
    assert c["crypto_position_pct"] == 0.05
    assert c["crypto_max_positions"] == 3
    assert c["crypto_tp_pct"] >= crypto.MIN_TP_FEE_MULT * 2 * crypto.TAKER_FEE
    assert c["crypto_symbols"] == ["BTC/USD"]


def test_repo_params_load():
    c = crypto_params()
    assert "BTC/USD" in c["crypto_symbols"] and c["crypto_position_pct"] <= crypto.MAX_ALLOC_PCT


def test_symbols():
    assert pair("BTCUSD") == "BTC/USD" and pair("eth/usd") == "ETH/USD" and flat("SOL/USD") == "SOLUSD"


# ---- signal

def mkbars(n=60, start=100.0, step=0.1, vol=10.0, last_close=None, last_vol=None):
    bs = []
    for i in range(n):
        c = start + step * i
        bs.append({"o": c, "h": c + 0.05, "l": c - 0.05, "c": c, "v": vol})
    if last_close is not None:
        bs[-1] = {**bs[-1], "c": last_close, "h": last_close}
    if last_vol is not None:
        bs[-1]["v"] = bs[-2]["v"] = last_vol
    return bs


def test_breakout_signal():
    f = features(mkbars(last_close=110, last_vol=30), C)
    ok, score, why = signal(f, C)
    assert ok and "breakout" in why
    f = features(mkbars(last_close=110, last_vol=10), C)   # no volume
    assert not signal(f, C)[0]


def test_trend_filter_and_bad_news():
    down = mkbars(step=-0.2)
    assert signal(features(down, C), C)[2] == "below 24h EMA"
    f = features(mkbars(last_close=110, last_vol=30), C)
    assert not signal(f, C, {"bias": "avoid", "reason": "exchange hack"})[0]


def test_news_signal_needs_price_confirmation():
    f = features(mkbars(), C)   # uptrend, no breakout volume
    assert not signal(f, C)[0]
    good = {"bias": "long", "score": 0.8, "reason": "ETF inflows", "price_at_call": f["last"] / 1.01}
    assert signal(f, C, good)[0]
    flat_px = {**good, "price_at_call": f["last"]}           # price hasn't moved since the call
    assert not signal(f, C, flat_px)[0]
    weak = {**good, "score": 0.5}
    assert not signal(f, C, weak)[0]


def test_not_enough_bars():
    assert signal(features(mkbars(n=10), C), C) == (False, 0.0, "not enough bars")


# ---- sizing and limits

def test_size_respects_position_pct_and_10pct_cap():
    qty, _ = size_crypto(account=ACCT, positions=[], entries_today=0, price=50000, C=C, day_pl=0)
    assert 0 < qty * 50000 <= 5000
    qty, why = size_crypto(account=ACCT, positions=[coinpos(mv=9990)], entries_today=0, price=50000, C=C, day_pl=0)
    assert qty == 0 and "10%" in why
    qty, _ = size_crypto(account=ACCT, positions=[coinpos(mv=7000)], entries_today=0, price=100, C=C, day_pl=0)
    assert qty * 100 <= 3000


def test_size_rejections():
    two = [coinpos("BTCUSD"), coinpos("ETHUSD")]
    assert size_crypto(account=ACCT, positions=two, entries_today=0, price=10, C=C, day_pl=0)[0] == 0
    assert size_crypto(account=ACCT, positions=[], entries_today=6, price=10, C=C, day_pl=0)[0] == 0
    assert size_crypto(account=ACCT, positions=[], entries_today=0, price=10, C=C, day_pl=-1000)[0] == 0
    no_cash = {**ACCT, "non_marginable_buying_power": "0"}
    assert size_crypto(account=no_cash, positions=[], entries_today=0, price=10, C=C, day_pl=0)[0] == 0
    off = {**C, "crypto_enabled": False}
    assert size_crypto(account=ACCT, positions=[], entries_today=0, price=10, C=off, day_pl=0)[0] == 0


def test_stock_positions_ignore_crypto_for_count():
    P = config.load_params()
    pos = [coinpos(f"C{i}USD", mv=1) for i in range(8)]
    assert size_entry("buy", account=ACCT, positions=pos, entries_today=0, price=100.0, tradable=True,
                      shortable=True, P=P)[0] > 0


def test_day_pl_counts_realized_and_unrealized():
    rows = [{"action": "exit", "pl": -300}, {"action": "exit", "pl": 100, "dry_run": True}, {"action": "buy"}]
    assert crypto_day_pl(rows, [coinpos(upl=-50), {"symbol": "AAPL", "unrealized_pl": "-999"}]) == -350


# ---- exits

def test_exit_reasons():
    t0 = NOW - timedelta(hours=1)
    kw = dict(entry=100.0, opened_at=t0, now=NOW, C=C)
    assert exit_reason(price=106, **kw) == "target"
    assert exit_reason(price=97, **kw) == "stop (code)"
    assert exit_reason(price=101, **kw) is None
    assert exit_reason(price=101, **{**kw, "opened_at": NOW - timedelta(hours=30)}).startswith("time stop")
    assert exit_reason(price=101, news={"bias": "avoid", "reason": "hack"}, **kw).startswith("bad news")


def test_net_pl_includes_fees():
    assert net_pl(100, 100, 10) == pytest.approx(-5.0)   # flat $1,000 round trip loses 2 x 0.25%
    assert net_pl(100, 105, 10) == pytest.approx(50 - 0.0025 * 205 * 10)


# ---- news filter

def test_classify():
    assert classify("Exchange X hacked, $200M drained") == "bad"
    assert classify("SEC sues Acme over accounting") == "bad"
    assert classify("Court dismisses lawsuit against Coinbase") is None
    assert classify("Acme to be acquired by Beta for $40 a share") == "takeover"
    assert classify("Acme reports record quarter") is None


def test_blocking_news_by_side_time_and_catalyst():
    items = [{"headline": "Acme hit with class action lawsuit", "created_at": "2026-11-28T11:00:00Z"},
             {"headline": "Acme agrees to buyout by PE firm", "created_at": "2026-11-28T09:00:00Z"}]
    assert blocking_news("buy", items)["headline"].startswith("Acme hit")
    assert blocking_news("short", items)["headline"].startswith("Acme agrees")
    assert blocking_news("buy", items, since=NOW) is None
    assert blocking_news("buy", items, exclude_headline=items[0]["headline"]) is None
    rows = headline_rows(items)
    assert rows[0]["flag"] == "bad" and len(rows) == 2


# ---- crypto news

def test_tag_coins_and_crypto_detection():
    coins = ["BTC", "ETH", "SOL"]
    assert tag_coins({"headline": "Bitcoin ETF sees record inflows", "symbols": []}, coins) == ["BTC"]
    assert tag_coins({"headline": "Strategy buys more", "symbols": ["MSTR"]}, coins) == ["BTC"]
    assert tag_coins({"headline": "x", "symbols": ["ETHUSD"]}, coins) == ["ETH"]
    assert tag_coins({"headline": "Solana network outage", "symbols": []}, coins) == ["SOL"]
    assert is_crypto({"headline": "Stablecoin bill passes Senate", "symbols": []})
    assert not is_crypto({"headline": "Marks & Spencer festive fundraising", "symbols": ["MKS"]})


def test_parse_crypto_calls():
    txt = '[{"id":"1","coin":"BTC","bias":"long","score":0.8,"reason":"r"},{"id":"2","coin":"ETH","bias":"short"}]'
    assert [c["coin"] for c in parse_calls(txt)] == ["BTC"]
    assert parse_calls("no") == []


def test_news_calls_expire(tmp_path, monkeypatch):
    f = tmp_path / "cs.json"
    f.write_text(json.dumps({"coins": {
        "BTC": {"bias": "long", "score": 0.8, "expires": (NOW + timedelta(hours=1)).isoformat()},
        "ETH": {"bias": "avoid", "score": 0.9, "expires": (NOW - timedelta(minutes=1)).isoformat()}}}))
    monkeypatch.setattr(crypto, "SENTIMENT_FILE", f)
    assert set(crypto.load_news_calls(NOW)) == {"BTC"}


def test_summarize():
    rows = [{"action": "buy", "result": "submitted", "est_fees": 25, "price": 100, "qty": 50},
            {"action": "exit", "pl": 120.0, "price": 104, "qty": 50},
            {"action": "buy", "result": "rejected: max crypto positions reached"}]
    s = summarize(rows, [coinpos(upl=-20)], [{"coin": "BTC", "bias": "long", "score": 0.7, "reason": "r"}])
    assert (s["entries"], s["exits"], s["wins"], s["losses"]) == (1, 1, 1, 0)
    assert s["day_pl"] == 100.0 and s["news_scored"] == 1 and len(s["open"]) == 1


# ---- integration with a fake Alpaca

class FakeAlpaca:
    def __init__(self, positions=(), orders=(), bars=None, quotes=None, news=()):
        self._positions, self._orders = list(positions), list(orders)
        self._bars, self._quotes, self._news = bars or {}, quotes or {}, list(news)
        self.submitted, self.canceled, self.closed = [], [], []

    def account(self):
        return ACCT

    def positions(self):
        return self._positions

    def orders(self, status="all", after=None, limit=500):
        return [o for o in self._orders if status != "open" or o["status"] in ("new", "accepted", "held")]

    def submit_order(self, **o):
        self.submitted.append(o)
        return {"id": f"o{len(self.submitted)}"}

    def cancel_order(self, oid):
        self.canceled.append(oid)

    def close_position(self, sym):
        self.closed.append(sym)

    def data(self, path, params=None):
        if path.endswith("/bars"):
            return {"bars": {s: self._bars.get(s, []) for s in params["symbols"].split(",")}}
        if path.endswith("/quotes"):
            return {"quotes": {s: self._quotes[s] for s in params["symbols"].split(",") if s in self._quotes}}
        if path == "/v1beta1/news":
            return {"news": self._news}
        return {}


@pytest.fixture
def tmp_journal(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "JOURNAL_DIR", tmp_path / "journal")
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(crypto, "SENTIMENT_FILE", tmp_path / "cs.json")
    monkeypatch.setattr(crypto, "STATUS_FILE", tmp_path / "crypto_status.json")
    monkeypatch.setattr(crypto.time, "sleep", lambda s: None)
    return tmp_path


def test_stock_flatten_leaves_crypto_alone(tmp_journal):
    from agent.trader import flatten
    api = FakeAlpaca(positions=[{"symbol": "AAPL", "asset_class": "us_equity", "qty": "10", "side": "long"},
                                coinpos()],
                     orders=[{"id": "s1", "symbol": "AAPL", "asset_class": "us_equity", "status": "new"},
                             {"id": "c1", "symbol": "BTC/USD", "asset_class": "crypto", "status": "new"}])
    flatten(api)
    assert api.closed == ["AAPL"] and api.canceled == ["s1"]
    api = FakeAlpaca(positions=[coinpos()], orders=[{"id": "c1", "symbol": "BTC/USD", "asset_class": "crypto",
                                                    "status": "new"}])
    flatten(api, include_crypto=True)
    assert api.closed == ["BTCUSD"] and api.canceled == ["c1"]


def test_crypto_tick_enters_breakout_with_stop_and_fee_math(tmp_journal):
    C2 = {**C, "crypto_symbols": ["BTC/USD", "ETH/USD"]}
    api = FakeAlpaca(bars={"BTC/USD": mkbars(last_close=110, last_vol=30), "ETH/USD": mkbars(step=-0.2)},
                     quotes={"BTC/USD": {"bp": 109.99, "ap": 110.01}, "ETH/USD": {"bp": 80, "ap": 80.01}})
    crypto._tick(api, C2, ACCT, [], dry_run=False)
    buys = [o for o in api.submitted if o["side"] == "buy"]
    assert len(buys) == 1 and buys[0]["symbol"] == "BTC/USD" and buys[0]["time_in_force"] == "ioc"
    assert float(buys[0]["qty"]) * 110.01 <= 5000
    row = crypto.journal_rows()[-1]
    assert row["result"] == "submitted" and row["est_fees"] > 0


def test_crypto_tick_places_stop_and_exits_on_target(tmp_journal):
    held = {**coinpos(), "avg_entry_price": "100", "qty": "10"}
    api = FakeAlpaca(positions=[held], bars={"BTC/USD": mkbars()}, quotes={"BTC/USD": {"bp": 99.5, "ap": 99.6}})
    crypto._tick(api, {**C, "crypto_symbols": ["BTC/USD"]}, ACCT, [held], dry_run=False)
    stops = [o for o in api.submitted if o["type"] == "stop_limit"]
    assert len(stops) == 1 and float(stops[0]["stop_price"]) == pytest.approx(97.5)
    api = FakeAlpaca(positions=[held], bars={"BTC/USD": mkbars()}, quotes={"BTC/USD": {"bp": 106, "ap": 106.1}},
                     orders=[{"id": "st", "symbol": "BTC/USD", "side": "sell", "status": "new",
                              "client_order_id": "agent-crypto-stop-BTCUSD-1"}])
    api.positions = lambda: []   # sold
    crypto._tick(api, {**C, "crypto_symbols": ["BTC/USD"]}, ACCT, [held], dry_run=False)
    assert "st" in api.canceled
    assert any(o["side"] == "sell" and o["type"] == "market" for o in api.submitted)
    ex = [r for r in crypto.journal_rows() if r["action"] == "exit"][-1]
    assert ex["result"] == "target" and ex["pl"] == pytest.approx(net_pl(100, 106, 10), abs=0.01)


def test_stock_entry_skips_on_bad_news_and_logs_headlines(tmp_journal):
    from agent.trader import enter
    api = FakeAlpaca(news=[{"headline": "Acme hit with SEC probe", "created_at": datetime.now(timezone.utc).isoformat(),
                            "symbols": ["ACME"]}])
    api.asset = lambda s: {"tradable": True, "shortable": True, "easy_to_borrow": True}
    api.latest_trades = lambda syms: {syms[0]: 50.0}
    e = enter(api, symbol="ACME", side="buy", price=50.0, kind="orb", signal_text="t", dry_run=True,
              P=config.load_params())
    assert e["result"].startswith("skipped: news filter") and e["headlines"][0]["flag"] == "bad"
    # The same headline as a news-path catalyst Claude already judged does not block itself.
    e = enter(api, symbol="ACME", side="short", price=50.0, kind="news", signal_text="t", dry_run=True,
              catalyst={"headline": "Acme hit with SEC probe"}, P=config.load_params())
    assert not e["result"].startswith("skipped: news filter")


def test_crypto_exits_on_named_coin_bad_news_and_stops_retrying(tmp_journal):
    held = {**coinpos(), "avg_entry_price": "100", "qty": "10"}
    (tmp_journal / "runs").mkdir()
    (tmp_journal / "runs" / "crypto-news.json").write_text(json.dumps({"items": [
        {"headline": "Bitcoin bridge exploit drains $300M", "coins": ["BTC"], "named": ["BTC"],
         "created_at": datetime.now(timezone.utc).isoformat()}]}))
    api = FakeAlpaca(positions=[held], bars={"BTC/USD": mkbars()}, quotes={"BTC/USD": {"bp": 101, "ap": 101.1}})
    api.positions = lambda: []
    crypto._tick(api, {**C, "crypto_symbols": ["BTC/USD"]}, ACCT, [held], dry_run=False)
    ex = [r for r in crypto.journal_rows() if r["action"] == "exit"][-1]
    assert ex["result"].startswith("bad news") and not [o for o in api.submitted if o["side"] == "buy"]


def test_journal_once(tmp_journal):
    rows = []
    for _ in range(3):
        crypto._journal_once({"symbol": "LTC/USD", "result": "skipped: spread too wide"}, rows)
    assert len(crypto.journal_rows()) == 1
