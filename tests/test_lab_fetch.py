from datetime import datetime, timedelta, timezone

import pandas as pd
import pytest

from lab import data

NOW = datetime(2026, 1, 1, 6, tzinfo=timezone.utc)


def page(start, n):
    return [{"t": (start + timedelta(minutes=15 * i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
             "o": 1, "h": 1, "l": 1, "c": 1, "v": 1} for i in range(n)]


class FakeAPI:
    """Serves 4-bar pages from 2026-01-01; fails with the given errors on chosen calls."""

    def __init__(self, fail=None):
        self.calls, self.fail = 0, fail or {}

    def data(self, path, params):
        self.calls += 1
        if self.calls in self.fail:
            raise RuntimeError(f"Alpaca GET {path} -> {self.fail[self.calls]}: too many requests")
        start = pd.Timestamp(params["start"])
        if params.get("page_token"):
            start = pd.Timestamp(params["page_token"])
        end = pd.Timestamp(params["end"])
        bars = [b for b in page(start, 4) if pd.Timestamp(b["t"]) < end]
        nxt = start + timedelta(hours=1)
        return {"bars": {params["symbols"]: bars}, "next_page_token": nxt.isoformat() if nxt < end else None}


@pytest.fixture(autouse=True)
def tmp_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("LAB_DATA_DIR", str(tmp_path))


def test_retries_429_with_growing_backoff():
    waits = []
    api = FakeAPI(fail={1: 429, 2: 429, 3: 503})
    out = data.fetch(api, ["BTC/USD"], start="2026-01-01", now=NOW, sleep=waits.append)
    assert out["BTC/USD"] == 24             # 6 hours of 15-minute bars, all closed by NOW
    assert len(waits) == 3 and waits[0] < waits[1] < waits[2]


def test_gives_up_on_non_transient_error_and_keeps_others_going():
    api = FakeAPI(fail={1: 403})
    out = data.fetch(api, ["BTC/USD", "ETH/USD"], start="2026-01-01", now=NOW, sleep=lambda s: None)
    assert str(out["BTC/USD"]).startswith("error") and out["ETH/USD"] == 24


def test_resumes_from_cache_after_being_cut_off():
    # every call from the 4th on is rate limited past the retry budget: the run dies partway through
    api = FakeAPI(fail={i: 429 for i in range(4, 100)})
    out = data.fetch(api, ["BTC/USD"], start="2026-01-01", now=NOW, sleep=lambda s: None, pages_per_save=2)
    assert str(out["BTC/USD"]).startswith("error")
    kept = data.load_symbol("BTC/USD")
    assert len(kept) == 12                  # the 3 pages fetched before the cut were saved
    out = data.fetch(FakeAPI(), ["BTC/USD"], start="2026-01-01", now=NOW, sleep=lambda s: None)
    assert out["BTC/USD"] == 12 and len(data.load_symbol("BTC/USD")) == 24


def test_save_replaces_the_cache_atomically(tmp_path, monkeypatch):
    # A reader must never see a half-written gzip (5 batch backtests crashed that way on 2026-12-07).
    import os
    from lab import data
    monkeypatch.setenv("LAB_DATA_DIR", str(tmp_path / "crypto"))
    (tmp_path / "crypto").mkdir()
    seen = []
    real = os.replace
    monkeypatch.setattr(data.os, "replace", lambda a, b: (seen.append((str(a), str(b))), real(a, b)))
    rows = [{"t": "2026-01-01T00:00:00Z", "o": 1, "h": 1, "l": 1, "c": 1, "v": 1}]
    data._save("BTC/USD", data._frame([]), rows, data.pd.Timestamp("2026-01-02", tz="UTC"))
    assert len(seen) == 1 and seen[0][1] == str(data.cache_path("BTC/USD"))
    assert len(data.load_symbol("BTC/USD")) == 1
    assert [p.name for p in (tmp_path / "crypto").iterdir()] == ["BTCUSD_15Min.csv.gz"]
