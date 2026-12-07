"""The idea backlog as code: every backlog plugin loads and doesn't peek, `lab batch` submits every passer,
discard keeps untested and queued files, waiting submissions aren't re-run, agent failures reach the recap."""
import subprocess

import numpy as np
import pandas as pd
import pytest

from lab import data as labdata
from lab import engine, gates, loop, plugin, trial_gates
from lab import limits as L
from lab import trial_limits as T
from test_lab import GOOD, bars, lab_dirs, write  # noqa: F401  (lab_dirs is a fixture)
from test_lab_trial import NOW, _data

# The human backlog (docs/strategy-ideas.md) coded as plugins; agent-written files are checked by the gates instead.
REPO_STRATEGIES = sorted(p.stem for p in plugin.STRATEGY_DIR.glob("*.py")
                         if p.stem != "__init__" and "docs/strategy-ideas.md" in p.read_text())


def _stock_bars(days=80, seed=3):
    rng = np.random.default_rng(seed)
    rows, px = [], 100.0
    for d in pd.bdate_range("2026-01-05", periods=days):
        px *= np.exp(rng.normal(0, 0.02))      # overnight gaps
        t0 = pd.Timestamp(d.date()).tz_localize("America/New_York") + pd.Timedelta(hours=9, minutes=30)
        for i in range(78):
            o = px
            px *= np.exp(rng.normal(0, 0.004))
            rows.append((t0 + pd.Timedelta(minutes=5 * i), o, max(o, px) * 1.001, min(o, px) * 0.999, px,
                         rng.lognormal(10, 1.0)))
    df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "v"])
    df["t"] = df["t"].dt.tz_convert("UTC")
    return df.set_index("t")


@pytest.mark.parametrize("name", REPO_STRATEGIES)
def test_backlog_strategy_loads_and_does_not_peek(name):
    s, _ = plugin.load(name)
    if s.asset == "stock":
        df = labdata.prepare(_stock_bars(), s.timeframe, "stock")
    else:
        df = labdata.prepare(bars(n=4 * 24 * 200, seed=5), s.timeframe)
    sig = engine.signals(s, df)
    assert sig.dtype == bool and len(sig) == len(df)
    assert engine.lookahead_probe(s, df, 15, seed=1) == 0


def test_gitignore_covers_the_venv_symlink():
    # goku_lab.sh links .venv into the lab worktree; `.venv/` only matched directories, so the loop guard
    # saw the symlink as an out-of-scope edit and reverted it every run (2026-12-05/06).
    r = subprocess.run(["git", "check-ignore", "-q", "--no-index", ".venv"], cwd=loop.ROOT)
    assert r.returncode == 0


def test_daily_budget_fits_the_whole_backlog_plus_agent_runs():
    assert L.MAX_BACKTESTS_PER_NIGHT >= len(REPO_STRATEGIES) + 24 * 3 // 2
    assert L.MAX_NEW_PER_NIGHT >= len(REPO_STRATEGIES)


def test_batch_submits_every_passer(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    _data(monkeypatch)
    monkeypatch.setattr(trial_gates, "trial_screen", lambda m: (m["trades"] > 0, [] if m["trades"] else ["no trades"]))
    names = [f"idea_{i}" for i in range(10)]
    for i, n in enumerate(names):
        write(sd, n, extra=f" & (df['v'] > -{i})")       # distinct code per file
    write(sd, "idea_dud", extra=" & False")
    out = dict(loop.auto_submit(led, NOW, by="batch"))
    assert all(out[n] == "auto-submitted" for n in names) and out["idea_dud"].startswith("not submitted")
    assert {r["by"] for r in led.rows() if r["event"] == "submit"} == {"batch"}


def test_discard_keeps_untested_and_queued_files(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    _data(monkeypatch)
    monkeypatch.setattr(trial_gates, "trial_screen", lambda m: (m["trades"] > 0, []))
    write(sd, "queued_one")
    write(sd, "failed_one", extra=" & False")
    write(sd, "crashed_one", extra=" & df['nope']")
    for n in ("queued_one", "failed_one", "crashed_one"):
        loop.backtest(n, led)
    write(sd, "untested_one", extra=" & (df['v'] > -1)")
    gone = loop.discard_unsubmitted(led)
    assert sorted(gone) == ["crashed_one", "failed_one"]
    assert (sd / "queued_one.py").exists() and (sd / "untested_one.py").exists()


def test_waiting_submission_is_not_rerun_while_the_lane_is_full(lab_dirs, monkeypatch):
    sd, led = lab_dirs
    _data(monkeypatch)
    monkeypatch.setattr(trial_gates, "trial_screen", lambda m: (True, []))
    monkeypatch.setattr(gates, "research_gate", lambda m: (False, ["dsr"]))
    for i in range(T.MAX_IN_TRIAL):
        led.append("submit", strategy=f"live_{i}", hash=f"h{i}", asset="crypto")
        led.append("stage", strategy=f"live_{i}", hash=f"h{i}", **{"from": "submitted", "to": "trial"}, reasons=[])
    write(sd, "late_one")
    loop.backtest("late_one", led, NOW)
    loop.submit("late_one", led, NOW, by="batch")
    monkeypatch.setattr(loop, "research_metrics", lambda *a, **k: pytest.fail("re-ran a backtest for a waiting idea"))
    assert loop.evaluate_submitted(led, NOW) == [("late_one", "waiting: trial lane full")]


def test_agent_failures_show_in_the_recap(lab_dirs, monkeypatch, tmp_path):
    _, led = lab_dirs
    monkeypatch.setattr(loop, "ROOT", tmp_path)
    assert loop.log_agent_run(led, "research", 0, 600)["ok"]
    r = loop.log_agent_run(led, "research", 1, 4, "Invalid API key. Please run /login")
    assert not r["ok"] and not loop.log_agent_run(led, "research", 0, 5)["ok"]   # exit 0 but did nothing
    loop.recap(led)
    md = next((tmp_path / "journal").glob("*-lab.md")).read_text()
    assert "research agent failed 2 of 3 runs" in md and "/login" in md
