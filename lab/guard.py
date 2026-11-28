"""Guards that keep the loop (and anyone else) from loosening risk limits. Used in code and in CI.

1. Protected values: the endpoints, BOUNDS and hard limits in agent/config.py, the crypto hard limits
   and CRYPTO_BOUNDS in agent/crypto.py, and the whole of agent/alpaca.py and lab/limits.py are pinned
   in lab/protected.lock.json. `check_protected` compares the working tree against the pin.
2. Loop scope: after the nightly agent run, `loop_scope` lists every changed path; anything outside
   lab/strategies/<new or unsubmitted>.py is a violation, gets reverted, and is logged.
3. Logs: the research and signal logs must keep their hash chain and only ever grow.
"""
import ast
import hashlib
import json
import subprocess
from pathlib import Path

from .ledger import LOG_DIR, ROOT, Ledger, is_append_only

LOCK = ROOT / "lab" / "protected.lock.json"
PROTECTED_CONSTANTS = {
    "agent/config.py": ["PAPER_BASE_URL", "DATA_BASE_URL", "BOUNDS", "MAX_GROSS_EXPOSURE", "MAX_DAILY_LOSS_PCT",
                        "PDT_MIN_EQUITY", "NO_NEW_ENTRIES_BEFORE_CLOSE_MIN", "FLATTEN_BEFORE_CLOSE_MIN",
                        "CLIENT_ORDER_PREFIX"],
    "agent/crypto.py": ["MAX_ALLOC_PCT", "MAX_DAILY_LOSS_PCT", "TAKER_FEE", "MIN_TP_FEE_MULT", "MAX_ORDER_NOTIONAL",
                        "CRYPTO_BOUNDS"],
}
PROTECTED_FILES = ["agent/alpaca.py", "lab/limits.py", "lab/gates.py", "lab/guard.py"]
# The loop may only add or edit strategy plugins. Everything else it touches is reverted.
LOOP_ALLOWED_PREFIX = "lab/strategies/"


def constants(path, names):
    """Literal values of module-level assignments, read with ast (never imported)."""
    tree = ast.parse((ROOT / path).read_text())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in names:
                    out[t.id] = ast.literal_eval(node.value)
    return out


def snapshot():
    snap = {"constants": {}, "files": {}}
    for path, names in PROTECTED_CONSTANTS.items():
        vals = constants(path, names)
        snap["constants"][path] = {k: (list(map(list, v.items())) if isinstance(v, dict) else v) for k, v in sorted(vals.items())}
    for f in PROTECTED_FILES:
        snap["files"][f] = hashlib.sha256((ROOT / f).read_bytes()).hexdigest()
    return snap


def check_protected(lock_text=None):
    """Problems if any protected value or file differs from the pin (default lab/protected.lock.json).

    CI passes the base branch's pin, so a change that edits a limit *and* re-pins it still fails.
    """
    want = json.loads(lock_text if lock_text is not None else LOCK.read_text())
    have = snapshot()
    problems = []
    for path, vals in want["constants"].items():
        for k, v in vals.items():
            got = have["constants"].get(path, {}).get(k)
            if json.dumps(got) != json.dumps(v):
                problems.append(f"{path}: {k} changed (pinned {v!r}, now {got!r})")
    for f, h in want["files"].items():
        if have["files"].get(f) != h:
            problems.append(f"{f} changed (sha256 differs from the pin)")
    return problems


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=30).stdout


def changed_paths():
    """Tracked changes plus untracked files in the working tree."""
    out = set()
    for ln in _git("status", "--porcelain", "--untracked-files=all").splitlines():
        p = ln[3:].strip()
        if " -> " in p:
            a, b = p.split(" -> ")
            out.update([a, b])
        else:
            out.add(p)
    return sorted(out)


def _log_ok(p):
    """Lab code writes these during the agent's run; accept them only if they are honest appends."""
    from .plugin import source_hash
    f = ROOT / p
    if p == "lablog/research.jsonl" or (p.startswith("lablog/signals/") and p.endswith(".jsonl")):
        old = subprocess.run(["git", "show", f"HEAD:{p}"], cwd=ROOT, capture_output=True, text=True).stdout
        return f.exists() and is_append_only(old, f.read_text()) and not Ledger(f).verify()
    if p.startswith("lablog/attempts/") and p.endswith(".py"):
        tracked = bool(_git("ls-files", "--", p).strip())
        return f.exists() and not tracked and source_hash(f.read_text()) == f.stem
    return p in ("lablog/results.tsv", "lablog/allocations.json")


def loop_scope(paths, submitted, log_ok=_log_ok):
    """Split paths into (allowed, violations) for the nightly agent's edits."""
    ok, bad = [], []
    for p in paths:
        name = Path(p).stem
        if p.startswith(LOOP_ALLOWED_PREFIX) and p.endswith(".py") and p.count("/") == 2 \
                and name != "__init__" and name not in submitted:
            ok.append(p)
        elif p.startswith("lablog/") and log_ok(p):
            ok.append(p)
        else:
            bad.append(p)
    return ok, bad


def enforce_loop_scope(ledger=None):
    """Revert every agent edit outside its scope and log the violation. Returns the reverted paths."""
    ledger = ledger or Ledger()
    submitted = {r["strategy"] for r in ledger.rows() if r["event"] == "submit"}
    _, bad = loop_scope(changed_paths(), submitted)
    for p in bad:
        tracked = bool(_git("ls-files", "--", p).strip())
        if tracked:
            _git("checkout", "HEAD", "--", p)
        else:
            try:
                (ROOT / p).unlink()
            except OSError:
                pass
    if bad:
        ledger.append("violation", paths=bad, action="reverted")
    return bad


def check_logs(base_ref=None):
    """Hash chains intact, and (given a git base ref) every log only appended to since that ref."""
    problems = []
    files = [LOG_DIR / "research.jsonl"] + sorted((LOG_DIR / "signals").glob("*.jsonl"))
    if base_ref:  # a log that existed at the base but was deleted is a rewrite too
        for rel in _git("ls-tree", "-r", "--name-only", base_ref, "--", "lablog").split():
            if rel.endswith(".jsonl") and ROOT / rel not in files:
                files.append(ROOT / rel)
    for f in files:
        if f.exists():
            problems += Ledger(f).verify()
        if base_ref:
            rel = f.relative_to(ROOT).as_posix()
            old = subprocess.run(["git", "show", f"{base_ref}:{rel}"], cwd=ROOT, capture_output=True, text=True).stdout
            new = f.read_text() if f.exists() else ""
            if old and not is_append_only(old, new):
                problems.append(f"{rel} was rewritten, not appended to")
    return problems


def write_lock():
    LOCK.write_text(json.dumps(snapshot(), indent=2, sort_keys=True) + "\n")
