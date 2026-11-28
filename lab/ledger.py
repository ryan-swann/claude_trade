"""Append-only, hash-chained research log.

Every row carries `prev`, the sha256 of the previous line, so editing or deleting any past row breaks
the chain. `verify` checks it; CI also checks that a change only appends lines. Stages are never stored
anywhere else: they are recomputed by replaying `stage` events, so the log is the single source of truth.
"""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = ROOT / "lablog"
RESEARCH_LOG = LOG_DIR / "research.jsonl"
SIGNAL_DIR = LOG_DIR / "signals"
GENESIS = "0" * 64


def _h(line):
    return hashlib.sha256(line.encode()).hexdigest()


def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Ledger:
    def __init__(self, path=RESEARCH_LOG):
        self.path = Path(path)

    def lines(self):
        if not self.path.exists():
            return []
        return [ln for ln in self.path.read_text().splitlines() if ln.strip()]

    def rows(self):
        return [json.loads(ln) for ln in self.lines()]

    def append(self, event, **fields):
        lines = self.lines()
        prev = _h(lines[-1]) if lines else GENESIS
        row = {"seq": len(lines), "ts": fields.pop("ts", None) or now_iso(), "event": event, **fields, "prev": prev}
        line = json.dumps(row, sort_keys=True, separators=(",", ":"), default=str)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a") as f:
            f.write(line + "\n")
        return row

    def verify(self):
        """Return a list of problems (empty means the chain is intact)."""
        problems, prev = [], GENESIS
        for i, ln in enumerate(self.lines()):
            try:
                row = json.loads(ln)
            except ValueError:
                problems.append(f"{self.path.name}:{i + 1} is not JSON")
                break
            if row.get("prev") != prev:
                problems.append(f"{self.path.name}:{i + 1} breaks the hash chain")
            if row.get("seq") != i:
                problems.append(f"{self.path.name}:{i + 1} has seq {row.get('seq')}, expected {i}")
            prev = _h(ln)
        return problems


def signal_ledger(name):
    return Ledger(SIGNAL_DIR / f"{name}.jsonl")


def is_append_only(old_text, new_text):
    old = [ln for ln in (old_text or "").splitlines() if ln.strip()]
    new = [ln for ln in (new_text or "").splitlines() if ln.strip()]
    return new[:len(old)] == old
