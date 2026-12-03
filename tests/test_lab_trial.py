"""The trial lane: submit/park/restore, the trial screen, auto-submit, real-fill reviews, and lab paper orders."""
import json
from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from agent import config, crypto, lab_trader
from lab import gates, loop, plugin, trial_gates
from lab import limits as L
from lab import trial_limits as T
from test_crypto import ACCT, C, FakeAlpaca, coinpos
from test_lab import GOOD, bars, lab_dirs, write  # noqa: F401  (lab_dirs is a fixture)

NOW = datetime(2026, 11, 28, 6, tzinfo=timezone.utc)

ALWAYS = '''
import pandas as pd
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "{name}"
    hypothesis = "Test plugin that always wants to be long, used to exercise the order path end to end."
    source = "tests"
    timeframe = "15Min"
    symbols = ("BTC/USD", "ETH/USD")
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 8

    def entries(self, df):
        return pd.Series(True, index=df.index)
'''


def _m(**kw):
    m = {"lookahead_mismatches": 0, "trades": 120, "mean": 0.003, "random_p": 0.1, "dsr": 0.6, "n_trials": 9,
         "folds": [{"trades": 30, "mean": -0.01}, {"trades": 30, "mean": 0.01}, {"trades": 30, "mean": 0.01},
                   {"trades": 30, "mean": -0.002}]}
    m.update(kw)
    return m


# ---- rules

def test_trial_screen_is_looser_than_research_gate_but_not_empty():
    assert not gates.research_gate(_m())[0]
    assert trial_gates.trial_screen(_m())[0]
    for bad in [dict(trades=20), dict(mean=-0.0001), dict(random_p=0.5), dict(lookahead_mismatches=2),
                dict(folds=[{"trades": 30, "mean": -0.01}] * 3 + [{"trades": 30, "mean": 0.01}])]:
        assert not trial_gates.trial_screen(_m(**bad))[0], bad


def test_trial_caps_sit_inside_human_limits():
    assert T.TRIAL_CAP_PCT * T.MAX_IN_TRIAL <= L.LAB_TOTAL_CAP_PCT <= crypto.MAX_ALLOC_PCT
    assert T.LAB_DAILY_LOSS_PCT < crypto.MAX_DAILY_LOSS_PCT


def _fills(**kw):
    f = {"trades": 35, "mean": 0.004, "psr": 0.9, "random_p": 0.05, "max_dd": 0.02}
    f.update(kw)
    return f


def test_trial_graduation_uses_holdout_thresholds():
    assert trial_gates.trial_graduates(_fills(), 20, 0.95)[0]
    assert not trial_gates.trial_graduates(_fills(trades=12), 20, None)[0]
    assert not trial_gates.trial_graduates(_fills(), 5, None)[0]
    assert not trial_gates.trial_graduates(_fills(psr=0.5), 30, None)[0]


def test_trial_retirement():
    r = {"max_dd": 0.05}
    assert trial_gates.trial_retire(_fills(trades=3), -0.004, 5, r, None)                 # lost too much
    assert trial_gates.trial_retire(_fills(trades=12, mean=-0.01, psr=0.1), 0, 20, r, None)
    assert trial_gates.trial_retire(_fills(trades=2), 0, T.TRIAL_DEAD_DAYS, r, None)       # no signals
    assert trial_gates.trial_retire(_fills(), 0, T.TRIAL_MAX_DAYS, r, None)                # timed out
    assert not trial_gates.trial_retire(_fills(trades=4, mean=-0.01, psr=0.1), -0.001, 10, r, None)


# ---- the loop

def _data(monkeypatch):
    data = {"BTC/USD": bars(6000, start="2026-03-01")}
    monkeypatch.setattr(loop, "bars_for", lambda s, end: {k: v[v.index < pd.Timestamp(end, tz="UTC")] for k, v in data.items()})


def test_submit_parks_file_and_evaluate_restores_it_into_trial(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    _data(monkeypatch)
    monkeypatch.setattr(gates, "research_gate", lambda m: (False, ["deflated Sharpe 0.60 < 0.95"]))
    monkeypatch.setattr(trial_gates, "trial_screen", lambda m: (True, []))
    write(sd, "momo_t")
    loop.backtest("momo_t", led, NOW)
    assert loop.submit("momo_t", led, NOW)["ok"]
    # Parked: nothing left in lab/strategies/ for the loop guard to revert (the 2026-11-29 bug).
    assert not (sd / "momo_t.py").exists()
    assert loop.evaluate_submitted(led, NOW) == [("momo_t", "trial")]
    assert (sd / "momo_t.py").exists() and loop.state(led)["momo_t"]["stage"] == "trial"
    a = loop.allocations(led)
    assert a["live_orders"] and a["strategies"]["momo_t"]["cap_pct"] == T.TRIAL_CAP_PCT
    assert loop.discard_unsubmitted(led) == []          # live strategies keep their file


def test_restore_refuses_tampered_archive(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    _data(monkeypatch)
    write(sd, "momo_x")
    h = loop.backtest("momo_x", led, NOW)["hash"]
    loop.submit("momo_x", led, NOW)
    (loop.ATTEMPTS_DIR / f"{h}.py").write_text("tampered")
    assert not loop.restore("momo_x", h)
    assert loop.evaluate_submitted(led, NOW) == [("momo_x", "rejected")]


def test_strict_and_trial_failures_are_rejected_with_both_reasons(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    _data(monkeypatch)
    write(sd, "momo_r")
    loop.backtest("momo_r", led, NOW)
    loop.submit("momo_r", led, NOW)
    assert loop.evaluate_submitted(led, NOW) == [("momo_r", "rejected")]
    reasons = loop.state(led)["momo_r"]["history"][-1]["reasons"]
    assert any(r.startswith("trial screen:") for r in reasons)


def test_auto_submit_backstops_a_do_nothing_night(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    _data(monkeypatch)
    monkeypatch.setattr(trial_gates, "trial_screen", lambda m: (m["trades"] > 0, [] if m["trades"] else ["no trades"]))
    write(sd, "idea_one")
    write(sd, "idea_two", extra=" & (df['v'] > 0)")
    out = dict(loop.auto_submit(led, NOW))
    assert out == {"idea_one": "auto-submitted", "idea_two": "auto-submitted"}
    subs = [r for r in led.rows() if r["event"] == "submit"]
    assert {r["by"] for r in subs} == {"evaluator"} and all(r["event"] != "violation" for r in led.rows())
    assert (sd / "idea_one.py").exists()        # evaluator submissions run after the guard: not parked


def test_trial_full_evicts_a_stale_loser(lab_dirs, monkeypatch, tmp_path):
    sd, led = lab_dirs
    monkeypatch.setattr(config, "JOURNAL_DIR", tmp_path / "journal")
    for i in range(T.MAX_IN_TRIAL):
        led.append("submit", strategy=f"old_{i}", hash=f"h{i}", ts="2026-10-01T00:00:00Z")
        led.append("stage", strategy=f"old_{i}", hash=f"h{i}", **{"from": "submitted", "to": "trial"}, reasons=[],
                   ts="2026-10-01T00:00:00Z")
    (tmp_path / "journal").mkdir()
    (tmp_path / "journal" / "2026-10-20-lab-trades.jsonl").write_text(
        json.dumps({"time": "2026-10-20T00:00:00Z", "strategy": "old_2", "action": "exit", "pl": -40, "ret": -0.02,
                    "symbol": "BTC/USD", "equity": 100000}) + "\n")
    assert loop.evict_for(led, "newcomer", NOW)
    st = loop.state(led)
    assert st["old_2"]["stage"] == "retired" and "evicted for newcomer" in st["old_2"]["history"][-1]["reasons"][0]


def test_idle_nights(tmp_path):
    from lab.ledger import Ledger
    led = Ledger(tmp_path / "r.jsonl")
    led.append("trial", strategy="a", hash="x", ts="2026-11-25T07:00:00Z")
    led.append("submit", strategy="a", hash="x", ts="2026-11-25T07:01:00Z")
    led.append("trial", strategy="b", hash="y", ts="2026-11-27T07:00:00Z")
    assert loop.idle_nights(led, NOW) == 2          # 11-26 and 11-27


def test_review_trial_retires_on_real_losses(lab_dirs, monkeypatch, tmp_path):
    sd, led = lab_dirs
    monkeypatch.setattr(config, "JOURNAL_DIR", tmp_path / "journal")
    write(sd, "momo_live")
    s, h = plugin.load("momo_live")
    led.append("submit", strategy="momo_live", hash=h, ts="2026-11-01T00:00:00Z")
    led.append("stage", strategy="momo_live", hash=h, **{"from": "submitted", "to": "trial"}, reasons=[],
               research={"mean": 0.004, "std": 0.03, "max_dd": 0.1}, ts="2026-11-01T00:00:00Z")
    (tmp_path / "journal").mkdir()
    rows = [{"time": f"2026-11-{d:02d}T10:00:00Z", "strategy": "momo_live", "action": "exit", "symbol": "BTC/USD",
             "pl": -120.0, "ret": -0.024, "equity": 100000} for d in range(2, 6)]
    (tmp_path / "journal" / "2026-11-05-lab-trades.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    full = bars(4000, start="2026-10-01")
    out = loop.review_live(led, NOW, loader=lambda s: {"BTC/USD": full})
    assert out == [("momo_live", "retired")]
    last = [r for r in led.rows() if r["event"] == "stage"][-1]
    assert last["forward"]["basis"] == "real paper fills" and "lost 0.48%" in last["reasons"][0]


# ---- lab paper orders (agent/lab_trader.py)

@pytest.fixture
def lab_env(tmp_path, monkeypatch):
    sd = tmp_path / "strategies"
    sd.mkdir()
    monkeypatch.setattr(plugin, "STRATEGY_DIR", sd)
    monkeypatch.setattr(config, "JOURNAL_DIR", tmp_path / "journal")
    monkeypatch.setattr(config, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(lab_trader, "ALLOC_FILE", tmp_path / "allocations.json")
    monkeypatch.setattr(lab_trader.time, "sleep", lambda s: None)
    monkeypatch.setattr(crypto.time, "sleep", lambda s: None)
    (sd / "always_on.py").write_text(ALWAYS.format(name="always_on"))
    _, h = plugin.load("always_on")
    alloc = {"live_orders": True, "strategies": {"always_on": {"stage": "trial", "cap_pct": 0.01, "hash": h}}}
    (tmp_path / "allocations.json").write_text(json.dumps(alloc))
    return tmp_path, h


LNOW = datetime(2026, 11, 28, 12, 5, tzinfo=timezone.utc)


def _bars_fn(syms, tf):
    idx = pd.date_range(end=LNOW - timedelta(minutes=20), periods=50, freq="15min", tz="UTC")  # last closes 11:50
    df = pd.DataFrame({"o": 100.0, "h": 101.0, "l": 99.0, "c": 100.0, "v": 1.0}, index=idx)
    return {s: df for s in syms}


Q = {"BTC/USD": {"bp": 99.99, "ap": 100.01}, "ETH/USD": {"bp": 49.99, "ap": 50.01}}
CB = {**C, "crypto_symbols": ["BTC/USD", "ETH/USD"]}


def test_lab_enters_small_with_tagged_order_once_per_bar(lab_env):
    api = FakeAlpaca(quotes=Q)
    lab_trader.tick(api, CB, now=LNOW, bars_fn=_bars_fn)
    buys = [o for o in api.submitted if o["side"] == "buy"]
    assert len(buys) == 2 and all(o["client_order_id"].startswith("agent-crypto-lab-b-") for o in buys)
    assert all(o["client_order_id"].endswith("-always_on") for o in buys)
    assert all(float(o["qty"]) * float(o["limit_price"]) <= 100000 * 0.01 / 2 * 1.002 for o in buys)
    rows = lab_trader.all_rows()
    assert {r["result"] for r in rows if r["action"] == "buy"} == {"submitted"} and all(r["bar"] for r in rows)
    lab_trader.tick(api, CB, now=LNOW, bars_fn=_bars_fn)           # same bar again: no new orders
    assert len([o for o in api.submitted if o["side"] == "buy"]) == 2


def test_lab_skips_stale_signal_and_busy_coin(lab_env):
    api = FakeAlpaca(quotes=Q, positions=[coinpos("BTCUSD")])     # BTC held by the sleeve
    lab_trader.tick(api, CB, now=LNOW, bars_fn=_bars_fn)
    buys = [o for o in api.submitted if o["side"] == "buy"]
    assert [o["symbol"] for o in buys] == ["ETH/USD"]
    assert any(r["result"] == "skipped: coin busy (held or has open orders)" for r in lab_trader.all_rows())
    api = FakeAlpaca(quotes=Q)
    lab_trader.tick(api, CB, now=LNOW + timedelta(minutes=30), bars_fn=_bars_fn)   # signal bar is 45 min old
    assert not api.submitted


def test_lab_respects_crypto_daily_loss_limit(lab_env):
    tmp, _ = lab_env
    (tmp / "journal").mkdir()
    lab_trader.journal({"strategy": "always_on", "action": "exit", "pl": -1100.0, "ret": -0.02, "symbol": "SOL/USD"})
    api = FakeAlpaca(quotes=Q)
    lab_trader.tick(api, CB, now=LNOW, bars_fn=_bars_fn)
    assert not [o for o in api.submitted if o["side"] == "buy"]
    assert any(r.get("result") == "skipped: crypto daily loss limit hit" for r in lab_trader.all_rows())


def _lab_position_api(bid):
    buy = {"id": "b1", "symbol": "BTC/USD", "side": "buy", "status": "filled", "filled_at": "2026-11-28T11:00:00Z",
           "filled_avg_price": "100", "client_order_id": "agent-crypto-lab-b-BTCUSD-1-always_on"}
    held = {**coinpos("BTCUSD"), "avg_entry_price": "100", "qty": "5"}
    api = FakeAlpaca(positions=[held], orders=[buy], quotes={**Q, "BTC/USD": {"bp": bid, "ap": bid + 0.01}},
                     bars={"BTC/USD": [{"t": "x", "o": 100, "h": 100, "l": 100, "c": 100, "v": 1}] * 60})
    return api, held


def test_lab_exits_on_its_own_target_and_sleeve_leaves_lab_coin_alone(lab_env):
    api, held = _lab_position_api(104.5)
    crypto._tick(api, {**C, "crypto_symbols": ["BTC/USD"]}, ACCT, [held], dry_run=False)
    assert not api.submitted                       # the sleeve neither sells nor stops a lab-owned coin
    lab_trader.tick(api, CB, now=LNOW, bars_fn=lambda syms, tf: {})
    sells = [o for o in api.submitted if o["side"] == "sell" and o["type"] == "market"]
    assert sells and sells[0]["client_order_id"].startswith("agent-crypto-lab-x-BTCUSD-")
    ex = [r for r in lab_trader.all_rows() if r["action"] == "exit"][-1]
    assert ex["strategy"] == "always_on" and ex["result"] == "target"
    assert ex["pl"] == pytest.approx(crypto.net_pl(100, 104.5, 5), abs=0.01)
    assert lab_trader.realized_today() == pytest.approx(ex["pl"])


def test_lab_places_its_own_stop_and_closes_retired_strategies(lab_env):
    tmp, _ = lab_env
    api, _ = _lab_position_api(100.5)
    lab_trader.tick(api, CB, now=LNOW, bars_fn=lambda syms, tf: {})
    stops = [o for o in api.submitted if o["type"] == "stop_limit"]
    assert len(stops) == 1 and float(stops[0]["stop_price"]) == pytest.approx(98.0)
    assert stops[0]["client_order_id"].startswith("agent-crypto-lab-s-")
    (tmp / "allocations.json").write_text(json.dumps({"live_orders": True, "strategies": {}}))
    api, _ = _lab_position_api(100.5)
    lab_trader.tick(api, CB, now=LNOW, bars_fn=lambda syms, tf: {})
    ex = [r for r in lab_trader.all_rows() if r["action"] == "exit"][-1]
    assert ex["result"].startswith("strategy no longer allocated")


def test_reconcile_resting_lab_stop(lab_env):
    api, _ = _lab_position_api(100)
    api._orders.append({"id": "s9", "symbol": "BTC/USD", "side": "sell", "status": "filled",
                        "filled_at": "2026-11-28T11:30:00Z", "filled_qty": "5", "filled_avg_price": "98",
                        "client_order_id": "agent-crypto-lab-s-BTCUSD-2-always_on"})
    api.positions = lambda: []
    lab_trader.tick(api, CB, now=LNOW, bars_fn=lambda syms, tf: {})
    lab_trader.tick(api, CB, now=LNOW, bars_fn=lambda syms, tf: {})
    ex = [r for r in lab_trader.all_rows() if r["action"] == "exit"]
    assert len(ex) == 1 and ex[0]["strategy"] == "always_on" and ex[0]["pl"] < 0
