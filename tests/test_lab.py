import json
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import pytest

from lab import engine, gates, guard, loop, plugin, stats
from lab import limits as L
from lab.ledger import Ledger, is_append_only

GOOD = '''
from lab.plugin import Strategy


class Plugin(Strategy):
    name = "{name}"
    hypothesis = "Closes above the 24-bar high on a rising EMA carry momentum that pays for costs."
    source = "docs/books/inside-the-black-box/trend-following.md"
    timeframe = "15Min"
    symbols = ("BTC/USD",)
    stop_pct, tp_pct, max_hold_bars = 0.02, 0.04, 48

    def entries(self, df):
        ema = df["c"].ewm(span=50, adjust=False).mean()
        return (df["c"] > ema) & (df["c"] > df["h"].shift(1).rolling(24).max()){extra}
'''


def bars(n=4000, seed=1, start="2026-01-01", drift=0.0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range(start, periods=n, freq="15min", tz="UTC")
    c = 100 * np.exp(np.cumsum(rng.normal(drift, 0.004, n)))
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) * (1 + rng.uniform(0, 0.002, n))
    l = np.minimum(o, c) * (1 - rng.uniform(0, 0.002, n))
    return pd.DataFrame({"o": o, "h": h, "l": l, "c": c, "v": rng.uniform(1, 2, n)}, index=idx)


@pytest.fixture
def lab_dirs(tmp_path, monkeypatch):
    sd = tmp_path / "strategies"
    sd.mkdir()
    monkeypatch.setattr(plugin, "STRATEGY_DIR", sd)
    monkeypatch.setattr(loop, "ATTEMPTS_DIR", tmp_path / "attempts")
    monkeypatch.setattr(loop, "LOG_DIR", tmp_path)
    monkeypatch.setattr(loop, "SHADOW_STATE", tmp_path / "shadow.json")
    monkeypatch.setattr("lab.ledger.SIGNAL_DIR", tmp_path / "signals")
    return sd, Ledger(tmp_path / "research.jsonl")


def write(sd, name, extra=""):
    (sd / f"{name}.py").write_text(GOOD.format(name=name, extra=extra))


# ---- plugin checks

def test_static_check_blocks_io_and_imports():
    assert plugin.static_check(GOOD.format(name="ok_one", extra="")) == []
    for bad in ["import os", "from agent import alpaca", "x = open('f')", "import pandas as pd\npd.read_csv('x')",
                "df.to_csv('x')", "().__class__", "eval('1')", "from pandas import read_csv", "from . import x"]:
        assert plugin.static_check(bad), bad


def test_validate_enforces_crypto_bounds(lab_dirs):
    sd, _ = lab_dirs
    write(sd, "too_wide")
    (sd / "too_wide.py").write_text((sd / "too_wide.py").read_text().replace("0.02, 0.04, 48", "0.2, 0.004, 9999"))
    with pytest.raises(plugin.PluginError) as e:
        plugin.load("too_wide")
    msg = str(e.value)
    assert "stop_pct" in msg and "tp_pct" in msg and "max_hold_bars" in msg


def test_name_must_match_file(lab_dirs):
    sd, _ = lab_dirs
    (sd / "file_name.py").write_text(GOOD.format(name="other_name", extra=""))
    with pytest.raises(plugin.PluginError):
        plugin.load("file_name")


# ---- engine

class Always(plugin.Strategy):
    name, symbols, stop_pct, tp_pct, max_hold_bars = "always", ("BTC/USD",), 0.02, 0.04, 3

    def entries(self, df):
        return pd.Series(True, index=df.index)


def test_enters_next_open_and_costs_both_sides():
    df = bars(10)
    tr = engine.run(Always(), {"BTC/USD": df}, df.index[0], df.index[-1] + timedelta(minutes=15))
    assert tr[0].entry_time == df.index[1].isoformat() and tr[0].entry_px == df["o"].iloc[1]
    t = tr[0]
    assert t.net_ret == pytest.approx(t.exit_px * (1 - L.COST_PER_SIDE) / (t.entry_px * (1 + L.COST_PER_SIDE)) - 1)
    # one position at a time: entries never overlap
    for a, b in zip(tr, tr[1:]):
        assert b.entry_time > a.exit_time


def test_stop_wins_when_both_hit_same_bar():
    o = np.array([100.0, 100, 100]); h = np.array([100.0, 110, 100]); l = np.array([100.0, 90, 100]); c = o.copy()
    j, px, why = engine.exit_for(o, h, l, c, 1, 0.02, 0.04, 5, 2)
    assert why == "stop" and px == pytest.approx(98.0)


def test_lookahead_probe_catches_future_peeking():
    class Peek(Always):
        def entries(self, df):
            return df["c"].shift(-1) > df["c"]
    df = bars(800)
    assert engine.lookahead_probe(Peek(), df, 20, 0) > 0
    assert engine.lookahead_probe(Always(), df, 20, 0) == 0


# ---- stats

def test_deflated_sharpe_bar_rises_with_trials():
    s = {"trades": 200, "sharpe": 0.15, "skew": 0.0, "kurt": 3.0}
    d1, b1 = stats.dsr(s, 1, [0.15])
    d50, b50 = stats.dsr(s, 50, [0.0] * 49 + [0.15])
    assert b1 == 0 and b50 > 0 and d50 < d1


def test_psr_and_random_p():
    assert stats.psr(0.2, 0, 200) > 0.99 and stats.psr(0.0, 0, 200) == pytest.approx(0.5)
    assert stats.random_p(1.0, [0, 0, 0]) == pytest.approx(0.25)


# ---- ledger

def test_ledger_chain_detects_tampering(tmp_path):
    led = Ledger(tmp_path / "r.jsonl")
    for i in range(3):
        led.append("note", i=i)
    assert led.verify() == []
    lines = led.path.read_text().splitlines()
    lines[1] = lines[1].replace('"i":1', '"i":9')
    led.path.write_text("\n".join(lines) + "\n")
    assert led.verify()
    assert is_append_only("a\nb\n", "a\nb\nc\n") and not is_append_only("a\nb\n", "a\nc\n")


# ---- gates

def _m(**kw):
    m = {"lookahead_mismatches": 0, "trades": 150, "mean": 0.002, "folds": [{"trades": 10, "mean": 0.01}] * 4,
         "random_p": 0.01, "dsr": 0.97, "n_trials": 3}
    m.update(kw)
    return m


def test_research_gate():
    assert gates.research_gate(_m())[0]
    for bad in [dict(trades=50), dict(mean=-0.001), dict(random_p=0.2), dict(dsr=0.5), dict(lookahead_mismatches=1),
                dict(folds=[{"trades": 10, "mean": -0.01}] * 2 + [{"trades": 10, "mean": 0.01}] * 2)]:
        assert not gates.research_gate(_m(**bad))[0], bad


def test_retire_on_decay():
    recent = {"trades": 30, "mean": -0.003}
    fwd = {"trades": 30, "max_dd": 0.01}
    assert gates.retire("paper", fwd, recent, 0.2, {"max_dd": 0.05}, 10, None)
    assert not gates.retire("paper", fwd, {"trades": 30, "mean": 0.001}, 0.7, {"max_dd": 0.05}, 10, None)


# ---- the loop end to end

NOW = datetime(2026, 11, 28, 6, tzinfo=timezone.utc)


def test_backtest_submit_evaluate_and_single_use(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    write(sd, "momo_a")
    data = {"BTC/USD": bars(6000, start="2026-03-01")}
    monkeypatch.setattr(loop, "bars_for", lambda s, end: {k: v[v.index < pd.Timestamp(end, tz="UTC")] for k, v in data.items()})
    assert not loop.submit("momo_a", led, NOW)["ok"]            # must backtest first
    r = loop.backtest("momo_a", led, NOW, note="first try")
    assert r["ok"] and r["metrics"]["n_trials"] == 1
    assert (loop.ATTEMPTS_DIR / f"{r['hash']}.py").exists()
    assert loop.submit("momo_a", led, NOW)["ok"]
    assert not loop.submit("momo_a", led, NOW)["ok"]            # names are single use
    out = loop.evaluate_submitted(led, NOW)
    assert out == [("momo_a", "rejected")]                      # random-walk data has no edge
    assert loop.state(led)["momo_a"]["stage"] == "rejected"
    assert led.verify() == []
    write(sd, "momo_b", extra=" & (df['v'] > 0)")
    loop.backtest("momo_b", led, NOW)
    assert loop.backtest("momo_b", led, NOW)["metrics"]["n_trials"] == 2   # same code twice = one trial
    assert loop.discard_unsubmitted(led) == ["momo_a", "momo_b"] and not (sd / "momo_b.py").exists()


def test_budget_and_crash_logging(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    (sd / "broken.py").write_text(GOOD.format(name="broken", extra="").replace("df[\"c\"] > ema", "df['nope'] > ema"))
    monkeypatch.setattr(loop, "bars_for", lambda s, end: {"BTC/USD": bars(600, start="2026-03-01")})
    r = loop.backtest("broken", led, NOW)
    assert not r["ok"] and led.rows()[-1]["event"] == "crash" and loop.trials(led) == {}
    monkeypatch.setattr(L, "MAX_BACKTESTS_PER_NIGHT", 1)
    # The ledger stamps rows with the wall clock, so the budget is counted for today's real date
    # (a fixed NOW broke this test once the date passed 2026-11-28).
    assert "budget" in loop.backtest("broken", led)["error"]


def test_holdout_is_used_once(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    write(sd, "momo_c")
    data = {"BTC/USD": bars(6000, start="2026-03-01")}
    monkeypatch.setattr(loop, "bars_for", lambda s, end: {k: v[v.index < pd.Timestamp(end, tz="UTC")] for k, v in data.items()})
    monkeypatch.setattr(gates, "research_gate", lambda m: (True, []))
    loop.backtest("momo_c", led, NOW)
    loop.submit("momo_c", led, NOW)
    loop.evaluate_submitted(led, NOW)
    assert sum(r["event"] == "holdout" for r in led.rows()) == 1
    assert loop.holdout_used(led, "momo_c", "x") and loop.holdout_used(led, "zzz", loop.state(led)["momo_c"]["hash"])


def test_allocations_capped():
    led_rows = []
    class FakeLedger:
        def rows(self):
            return led_rows
    for i, stg in enumerate(["promoted", "promoted", "promoted", "paper", "paper", "paper"]):
        led_rows.append({"event": "submit", "strategy": f"s{i}", "hash": str(i), "ts": f"2026-11-0{i + 1}T00:00:00Z"})
        led_rows.append({"event": "stage", "strategy": f"s{i}", "hash": str(i), "from": "x", "to": stg,
                         "ts": f"2026-11-0{i + 1}T01:00:00Z"})
    a = loop.allocations(FakeLedger())
    assert a["total_cap_pct"] <= L.LAB_TOTAL_CAP_PCT + 1e-9 and a["live_orders"] is False
    assert all(v["cap_pct"] <= L.STAGE_CAP_PCT[v["stage"]] for v in a["strategies"].values())


# ---- guard

def test_protected_values_match_pin():
    assert guard.check_protected() == []


def test_protected_detects_loosened_bounds(monkeypatch):
    snap = guard.snapshot()
    snap["constants"]["agent/crypto.py"]["MAX_ALLOC_PCT"] = 0.5
    monkeypatch.setattr(guard, "snapshot", lambda: snap)
    assert any("MAX_ALLOC_PCT" in p for p in guard.check_protected())


def test_loop_scope():
    ok, bad = guard.loop_scope(
        ["lab/strategies/new_idea.py", "lab/strategies/live_one.py", "agent/config.py", "lab/limits.py",
         "lab/strategies/__init__.py", "lab/strategies/sub/x.py", "params.json", "lablog/research.jsonl"],
        submitted={"live_one"}, log_ok=lambda p: p == "lablog/research.jsonl")
    assert ok == ["lab/strategies/new_idea.py", "lablog/research.jsonl"]
    assert "lab/strategies/live_one.py" in bad and "agent/config.py" in bad and "lab/limits.py" in bad


def test_shadow_signals_match_replay_and_review(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    write(sd, "momo_live")
    s, h = plugin.load("momo_live")
    led.append("submit", strategy="momo_live", hash=h, ts="2026-11-01T00:00:00Z")
    led.append("stage", strategy="momo_live", hash=h, **{"from": "submitted", "to": "shadow"}, reasons=[],
               research={"mean": 0.001, "std": 0.02, "max_dd": 0.05}, ts="2026-11-01T00:00:00Z")
    full = bars(4000, start="2026-10-01")
    now = full.index[-1] + timedelta(minutes=15)
    loader = lambda s: {"BTC/USD": full}
    # live: tick bar by bar over the last stretch; each tick only sees bars that had closed
    for cut in range(len(full) - 300, len(full) + 1, 50):
        loop.shadow_tick(led, full.index[cut - 1], loader=lambda s, c=cut: {"BTC/USD": full.iloc[:c]})
    logged = [r for r in Ledger(loop.LOG_DIR / "signals" / "momo_live.jsonl").rows() if r["event"] == "signal"]
    assert logged and all(pd.Timestamp(r["bar"]) >= pd.Timestamp("2026-11-01", tz="UTC") for r in logged)
    m = loop.signal_match("momo_live", s, {"BTC/USD": full}, None, now)
    assert m == 1.0
    out = loop.review_live(led, now, loader=loader)
    assert out[0][0] == "momo_live" and loop.state(led)["momo_live"]["stage"] in ("shadow", "retired", "paper")
