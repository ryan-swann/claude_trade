"""The backtest harness must test the strategy that trades: these check the replay against the live code."""
import json
from datetime import timedelta

import numpy as np
import pandas as pd
import pytest

from agent import crypto
from backtest import candidates, gate, metrics, replay, research, verify

C = crypto.crypto_params(crypto.DEFAULTS)


def minute_bars(days=4, seed=1, start="2025-03-01", drift=0.0, vol=0.0015):
    rng = np.random.default_rng(seed)
    n = days * 1440
    idx = pd.date_range(start, periods=n, freq="1min", tz="UTC").as_unit("ns")
    r = rng.normal(drift, vol, n)
    c = 100 * np.exp(np.cumsum(r))
    o = np.concatenate([[100.0], c[:-1]])
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, vol / 3, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, vol / 3, n)))
    v = rng.gamma(1.0, 1.0, n) * (1 + 5 * (rng.random(n) < 0.02))
    return pd.DataFrame({"o": o, "h": h, "l": l, "c": c, "v": v}, index=idx)


def test_windowed_ema_is_live_ema():
    c = np.random.default_rng(0).normal(100, 1, 400)
    got = candidates.windowed_ema(c, 96)
    for t in (159, 200, 399):
        assert got[t] == pytest.approx(crypto.ema(list(c[t - 159:t + 1]), 96), rel=1e-12)


def test_vectorised_breakout_matches_live_signal():
    df = minute_bars(days=6, seed=3).resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"})
    s = candidates.LiveBreakout()
    sig = s.entries(df).to_numpy()
    recs = replay._records(df)
    for t in range(170, len(df)):
        ok, _, _ = crypto.signal(crypto.features(recs[t - 159:t + 1], C), C, None)
        assert ok == bool(sig[t]), t


def test_replay_window_is_what_live_sees():
    m1 = minute_bars(days=4, seed=5)
    start, end = "2025-03-03", "2025-03-04"
    coin = replay.precompute("BTC/USD", m1, start, end, C)
    # rebuild one tick by hand: 15-minute bars from the last 40h, the newest still forming
    i = 100
    t = pd.Timestamp(coin.ticks[i], tz="UTC")
    seen = m1[(m1.index >= t.floor("15min") - timedelta(hours=40)) & (m1.index < t)]
    bars = seen.resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna()
    bars = bars[bars.index >= t - timedelta(hours=40)]
    f = crypto.features(replay._records(bars), C)
    ok, score, _ = crypto.signal(f, C, None)
    assert coin.ok[i] == ok and coin.score[i] == pytest.approx(score)
    assert coin.mid[i] == m1["c"][m1.index < t - timedelta(minutes=0)].iloc[-1]


def _coin_from_path(prices, start="2025-03-01"):
    idx = pd.date_range(start, periods=len(prices), freq="1min", tz="UTC").as_unit("ns")
    p = np.asarray(prices, float)
    m1 = pd.DataFrame({"o": p, "h": p, "l": p, "c": p, "v": 1.0}, index=idx)
    return replay.precompute("BTC/USD", m1, idx[0] + timedelta(minutes=5), idx[-1], C,
                             costs=replay.Costs(spread_mult=0.0, slippage=0.0))


def test_exit_resting_stop_target_and_time():
    co = replay.Costs(fee=0.0, spread_mult=0.0, slippage=0.0)
    flat = [100.0] * (60 * 30)
    coin = _coin_from_path(flat[:30] + [97.0] * 100 + flat[130:])          # gaps through the 2.5% stop
    t, px, why = replay._exit(coin, 0, 100.0, C, co)
    assert why.startswith("stop (resting") and px == pytest.approx(97.0)    # fills at the open, above the limit
    coin = _coin_from_path(flat[:30] + [96.0] * 100 + flat[130:])          # gaps below the stop-limit's limit
    t, px, why = replay._exit(coin, 0, 100.0, C, co)
    assert why == "stop (code)" and px == pytest.approx(96.0)              # the code-side stop sells at the tick
    coin = _coin_from_path(flat[:30] + [106.0] * 100 + flat[130:])
    assert replay._exit(coin, 0, 100.0, C, co)[2] == "target"
    coin = _coin_from_path(flat)
    t, px, why = replay._exit(coin, 0, 100.0, C, co)
    assert why.startswith("time stop") and t - coin.ticks[0] == 24 * 3600 * 10 ** 9


def test_simulate_respects_live_portfolio_rules():
    coins = []
    for k, sym in enumerate(["BTC/USD", "ETH/USD", "SOL/USD"]):
        coin = _coin_from_path([100.0] * (60 * 48))
        coin.symbol = sym
        coin.ok[:] = True                                      # a signal on every tick, every coin
        coin.score[:] = 1 + k
        coins.append(coin)
    trades = replay.simulate(coins, C, replay.Costs(fee=0.0, spread_mult=0.0, slippage=0.0))
    starts = sorted(pd.Timestamp(t.entry_time) for t in trades)
    assert starts and len([s for s in starts if s == starts[0]]) == C["crypto_max_positions"]
    assert {t.symbol for t in trades if pd.Timestamp(t.entry_time) == starts[0]} == {"SOL/USD", "ETH/USD"}
    for t in trades:
        assert t.qty * t.entry_px <= replay.EQUITY * C["crypto_position_pct"] + 1e-6


def test_cost_trades_charges_fee_slippage_and_half_spread():
    from lab.engine import Trade
    t = Trade("BTC/USD", "2025-03-01T00:00:00+00:00", "2025-03-01T01:00:00+00:00", 100.0, 102.0, 0.0, "target")
    co = replay.Costs(fee=0.0025, spread_mult=1.0, slippage=0.0005)
    sp = {"BTC/USD": pd.Series({pd.Period("2025-03", "M"): 0.002})}
    (out,) = research.cost_trades([t], co, sp, None)
    c = 0.0025 + 0.0005 + 0.001
    assert out.net_ret == pytest.approx(102 * (1 - c) / (100 * (1 + c)) - 1)
    assert research.cost_trades([t], co, sp, max_spread=0.0015) == []


def test_candidates_do_not_look_ahead():
    df = minute_bars(days=8, seed=9).resample("15min").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"})
    from lab.engine import lookahead_probe
    for name, (cls, grid) in candidates.GRIDS.items():
        s = cls(**grid[0])
        rule = research.RULES[s.timeframe]
        bars = df.resample(rule).agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna()
        assert lookahead_probe(s, bars, 8, 1) == 0, name


def test_metrics_basics():
    from lab.engine import Trade
    tr = [Trade("BTC/USD", f"2025-03-0{d}T00:00:00+00:00", f"2025-03-0{d}T05:00:00+00:00", 1, 1, r, "x")
          for d, r in [(1, 0.02), (2, -0.01), (3, 0.01)]]
    m = metrics.summarize(tr, "2025-03-01", "2025-03-05", position_pct=0.05, equity=100_000)
    assert m["trades"] == 3 and m["win_rate"] == pytest.approx(2 / 3)
    assert m["total_pct"] == pytest.approx(0.02 * 0.05)
    assert m["max_dd_pct"] == pytest.approx(0.01 * 0.05)
    assert m["profit_factor"] == pytest.approx(3.0)


def test_gate_reverts_only_crypto_keys(tmp_path):
    base, new = tmp_path / "a.json", tmp_path / "b.json"
    base.write_text(json.dumps({"crypto_stop_pct": 0.025, "stop_loss_pct": 0.02}))
    new.write_text(json.dumps({"crypto_stop_pct": 0.04, "stop_loss_pct": 0.03}))
    assert gate.crypto_diff(gate.read_params(str(base)), gate.read_params(str(new))) == {"crypto_stop_pct": (0.025, 0.04)}
    assert gate.revert(str(base), str(new)) == ["crypto_stop_pct"]
    assert json.loads(new.read_text()) == {"crypto_stop_pct": 0.025, "stop_loss_pct": 0.03}
    ok, rep = gate.check(str(base), str(base), fetch=False)
    assert ok and "no crypto setting changed" in rep


def test_replay_matches_live_journal():
    """Every live crypto buy should be a replay signal too (skips until crypto has live trades + data)."""
    buys = verify.journal_buys()
    if not buys:
        pytest.skip("no live crypto buys in journal/ yet")
    try:
        m, n, misses = verify.check(buys)
    except FileNotFoundError:
        pytest.skip("no cached bars (python -m backtest.data download)")
    assert m / n >= 0.9, misses[:5]


def test_partial_month_in_cache_is_refetched(tmp_path, monkeypatch):
    """A month saved while it was still running must be fetched again later, not kept as finished."""
    import os
    from backtest import data
    monkeypatch.setenv("BACKTEST_DATA_DIR", str(tmp_path))
    d = data.sym_dir("ETH/USD")
    d.mkdir(parents=True)
    m = pd.Period("2025-11", "M")
    partial, final = d / "2025-11.parquet", d / "2025-10.parquet"
    for p, written in ((partial, "2025-11-29T16:27Z"), (final, "2025-11-01T00:30Z")):
        minute_bars(days=1, start=written[:10]).to_parquet(p)
        ts = pd.Timestamp(written).timestamp()
        os.utime(p, (ts, ts))
    assert not data.is_final(partial, m) and data.is_final(final, m - 1)
    fetched = []
    monkeypatch.setattr(data, "fetch", lambda sym, a, b, tf: fetched.append(a[:7]) or minute_bars(days=1, start=a[:10]))
    data.download(["ETH/USD"], start="2025-10-01", end="2025-11-30", workers=1)
    assert fetched == ["2025-11"]


def test_verify_flags_cache_gap_instead_of_a_miss(tmp_path, monkeypatch):
    """Bars that stop before a live buy are a data problem, reported as such, not a strategy mismatch."""
    from backtest import data
    monkeypatch.setenv("BACKTEST_DATA_DIR", str(tmp_path))
    d = data.sym_dir("ETH/USD")
    d.mkdir(parents=True)
    minute_bars(days=3, start="2025-03-01").to_parquet(d / "2025-03.parquet")
    buy = {"symbol": "ETH/USD", "time": "2025-03-05T02:41:03+00:00", "action": "buy", "result": "submitted"}
    with pytest.raises(verify.CacheGap):
        verify.check([buy], C=C)
