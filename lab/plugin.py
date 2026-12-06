"""The strategy plugin interface, plus the static checks every plugin must pass before it runs.

A plugin is one file `lab/strategies/<name>.py` holding one subclass of `Strategy`:

    from lab.plugin import Strategy

    class Plugin(Strategy):
        name = "ema_trend_breakout"           # must equal the file name
        hypothesis = "Breakouts above the 1H 100 EMA earn more after costs than random entries, because ..."
        source = "docs/books/inside-the-black-box/trend-following.md"
        timeframe = "1Hour"
        stop_pct, tp_pct, max_hold_bars = 0.025, 0.05, 24

        def entries(self, df):
            ema = df["c"].ewm(span=100, adjust=False).mean()
            return (df["c"] > ema) & (df["c"] > df["h"].shift(1).rolling(24).max())

`entries` gets one symbol's bars (UTC index, columns o h l c v, oldest first) and returns a boolean
Series on the same index. True on a bar means "enter at the NEXT bar's open". The engine handles
exits (stop, target, time stop), costs and sizing; a plugin cannot place orders, read files or import
anything beyond math/numpy/pandas.

Stock plugins set `asset = "stock"`: 5Min or 15Min bars of regular-session IEX data for names in
universe.txt (default: the 30 largest), `side = "long"` or `"short"`, entries only 9:35 AM to 3:30 PM ET,
and the engine closes every position by the end of the day (see lab/stock_limits.py). `df` then also has
a `session` column (the New York trading date) so plugins can reset per day, e.g. for VWAP or the open.
"""
import ast
import hashlib
import importlib.util
import re
from pathlib import Path

from agent import config, crypto

from . import limits, stock_limits

STRATEGY_DIR = Path(__file__).resolve().parent / "strategies"
NAME_RE = re.compile(r"^[a-z][a-z0-9_]{2,47}$")

ALLOWED_IMPORTS = {"math", "statistics", "numpy", "pandas", "typing", "dataclasses", "lab.plugin", "lab"}
BANNED_NAMES = {"open", "exec", "eval", "compile", "__import__", "globals", "locals", "vars", "getattr",
                "setattr", "delattr", "input", "breakpoint", "exit", "quit", "memoryview", "help"}
BANNED_ATTRS = {"to_csv", "to_pickle", "to_parquet", "to_json", "to_excel", "to_sql", "to_hdf", "to_feather",
                "to_clipboard", "to_markdown", "to_html", "to_latex", "to_xml", "to_stata", "eval", "query",
                "io", "os", "sys", "system", "load", "save", "savez", "savetxt", "loadtxt", "genfromtxt",
                "fromfile", "tofile", "memmap", "ctypes", "lib", "testing", "pipe", "apply_along_axis"}


class PluginError(ValueError):
    pass


class Strategy:
    name = ""
    hypothesis = ""
    source = ""
    asset = "crypto"            # or "stock"
    side = "long"               # "short" for stock plugins only
    timeframe = "15Min"
    symbols = None              # None: every crypto symbol, or the default stock list
    params = {}
    stop_pct = 0.025
    tp_pct = 0.05
    max_hold_bars = 96

    def entries(self, df):  # pragma: no cover - interface
        raise NotImplementedError


def source_hash(text):
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def static_check(text):
    """Reject plugin source that could do anything but compute signals. Returns a list of problems."""
    problems = []
    if len(text.splitlines()) > limits.MAX_STRATEGY_LINES:
        problems.append(f"more than {limits.MAX_STRATEGY_LINES} lines")
    try:
        tree = ast.parse(text)
    except SyntaxError as e:
        return [f"syntax error: {e}"]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.name not in ALLOWED_IMPORTS and a.name.split(".")[0] not in ("numpy", "pandas"):
                    problems.append(f"import {a.name} not allowed")
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level or (mod not in ALLOWED_IMPORTS and mod.split(".")[0] not in ("numpy", "pandas")):
                problems.append(f"from {mod} import not allowed")
            if mod.split(".")[0] in ("numpy", "pandas") and any(a.name.startswith("read_") or a.name in BANNED_ATTRS for a in node.names):
                problems.append(f"from {mod} import of I/O not allowed")
        elif isinstance(node, ast.Name) and node.id in BANNED_NAMES:
            problems.append(f"name {node.id} not allowed")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_") or node.attr.startswith("read_") or node.attr in BANNED_ATTRS:
                problems.append(f"attribute .{node.attr} not allowed")
        elif isinstance(node, (ast.Global, ast.Nonlocal)):
            problems.append("global/nonlocal not allowed")
    return sorted(set(problems))


def symbols_of(s):
    if s.symbols:
        return tuple(s.symbols)
    return stock_limits.DEFAULT_STOCK_SYMBOLS if s.asset == "stock" else limits.SYMBOLS


def timeframes(asset):
    return stock_limits.STOCK_TIMEFRAMES if asset == "stock" else limits.TIMEFRAMES


def validate_stock(s):
    problems = []
    if s.timeframe not in stock_limits.STOCK_TIMEFRAMES:
        problems.append(f"stock timeframe must be one of {sorted(stock_limits.STOCK_TIMEFRAMES)}")
    syms = tuple(s.symbols or ())
    if not syms or not set(syms) <= set(stock_limits.STOCK_SYMBOLS):
        problems.append("symbols must be a non-empty subset of universe.txt")
    if len(syms) > stock_limits.MAX_STOCK_SYMBOLS:
        problems.append(f"at most {stock_limits.MAX_STOCK_SYMBOLS} stock symbols per plugin")
    for key, attr in (("stop_loss_pct", "stop_pct"), ("take_profit_pct", "tp_pct")):
        lo, hi = config.BOUNDS[key]
        if not (lo <= float(getattr(s, attr)) <= hi):
            problems.append(f"{attr} must be in [{lo}, {hi}]")
    mins = stock_limits.STOCK_TIMEFRAMES.get(s.timeframe, 5)
    if not (1 <= int(s.max_hold_bars) and int(s.max_hold_bars) * mins <= 390):
        problems.append("max_hold_bars must be >= 1 and fit inside one session (390 minutes)")
    return problems


def validate(s):
    """Check a loaded plugin's declared settings against the lab and crypto / stock limits."""
    problems = []
    if s.asset not in ("crypto", "stock"):
        return ["asset must be 'crypto' or 'stock'"]
    if s.side not in ("long", "short") or (s.side == "short" and s.asset != "stock"):
        problems.append("side must be 'long' (crypto) or 'long'/'short' (stock)")
    s.symbols = symbols_of(s)
    if not NAME_RE.match(s.name or ""):
        problems.append("name must be lower_snake_case, 3-48 chars")
    if len((s.hypothesis or "").strip()) < 40:
        problems.append("hypothesis must state the idea and why it should work (40+ chars)")
    if not (s.source or "").strip():
        problems.append("source must name where the idea came from")
    if not isinstance(s.params, dict):
        problems.append("params must be a dict")
    if s.asset == "stock":
        return problems + validate_stock(s)
    if s.timeframe not in limits.TIMEFRAMES:
        problems.append(f"timeframe must be one of {sorted(limits.TIMEFRAMES)}")
    syms = tuple(s.symbols or ())
    if not syms or not set(syms) <= set(limits.SYMBOLS):
        problems.append(f"symbols must be a non-empty subset of {list(limits.SYMBOLS)}")
    lo, hi = crypto.CRYPTO_BOUNDS["crypto_stop_pct"]
    if not (lo <= float(s.stop_pct) <= hi):
        problems.append(f"stop_pct must be in [{lo}, {hi}]")
    lo, hi = crypto.CRYPTO_BOUNDS["crypto_tp_pct"]
    min_tp = crypto.MIN_TP_FEE_MULT * 2 * crypto.TAKER_FEE
    if not (max(lo, min_tp) <= float(s.tp_pct) <= hi):
        problems.append(f"tp_pct must be in [{max(lo, min_tp)}, {hi}]")
    max_hours = crypto.CRYPTO_BOUNDS["crypto_max_hold_hours"][1]
    mins = limits.TIMEFRAMES.get(s.timeframe, 15)
    if not (1 <= int(s.max_hold_bars) and int(s.max_hold_bars) * mins <= max_hours * 60):
        problems.append(f"max_hold_bars must be >= 1 and at most {max_hours}h")
    return problems


def path_for(name):
    if not NAME_RE.match(name or ""):
        raise PluginError(f"bad strategy name {name!r}")
    return STRATEGY_DIR / f"{name}.py"


def load(name, path=None):
    """Static-check, import and validate a plugin. Returns (instance, source_hash)."""
    p = Path(path) if path else path_for(name)
    if not p.exists():
        raise PluginError(f"no strategy file {p}")
    text = p.read_text()
    problems = static_check(text)
    if problems:
        raise PluginError("static check failed: " + "; ".join(problems))
    spec = importlib.util.spec_from_file_location(f"lab_strategy_{name}", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    classes = [v for v in vars(mod).values()
               if isinstance(v, type) and issubclass(v, Strategy) and v is not Strategy]
    if len(classes) != 1:
        raise PluginError("file must define exactly one Strategy subclass")
    s = classes[0]()
    if s.name != name:
        raise PluginError(f"class name attribute {s.name!r} must equal file name {name!r}")
    problems = validate(s)
    if problems:
        raise PluginError("invalid settings: " + "; ".join(problems))
    return s, source_hash(text)
