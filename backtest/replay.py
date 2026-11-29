"""Faithful offline replay of the live crypto sleeve (agent/crypto.py), on 1-minute history.

It calls the live `features`, `signal`, `exit_reason`, `size_crypto` and `crypto_params` themselves,
so a backtest can't drift from what trades. It imitates the live loop as closely as bar data allows:

- A tick every 5 minutes. At tick t the code sees 15-minute bars from the last 40 hours, the newest one
  still forming (built from the 1-minute bars before t), exactly what `crypto.bars()` returns live.
- Prices at a tick: mid = close of the last finished minute; bid/ask = mid -/+ half the quoted spread
  (Alpaca's own book, sampled per coin per month by `backtest.data spreads`). Entries skip when the
  spread is above `crypto_max_spread_pct`, as live does.
- Entries: ranked by the live score, IOC buy at the ask (+ slippage). All live portfolio rules apply:
  max positions, entries per New York day, cooldown after an exit, position size, the 10% sleeve cap and
  the 1%-of-equity daily loss stop.
- Exits: the resting GTC stop-limit (stop at entry*(1-stop), limit 1% below) fills on the first minute
  that trades through the stop, at the stop or the open if it gapped (no fill if it gapped below the
  limit; then the code-side stop sells at the next tick). Target, code-side stop and the time stop are
  checked at ticks against the bid, through the live `exit_reason`.
- Fees: `fee` per side on entry and exit (taker by default: 0.25%).

What it can't replay: Claude's news calls and headline blocks (news models may already know how old
stories ended, so they are not backtestable honestly; see docs/backtesting.md). News is off here.
"""
from dataclasses import asdict, dataclass, field
from datetime import timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from agent import crypto

ET = ZoneInfo("America/New_York")
TICK = pd.Timedelta(minutes=5)
WINDOW = pd.Timedelta(hours=40)       # what crypto._tick asks Alpaca for
EQUITY = 100_000.0                     # notional account equity; results are also given in % of it


@dataclass
class Costs:
    name: str = "base"
    fee: float = crypto.TAKER_FEE         # per side
    spread_mult: float = 1.0              # x the sampled half spread
    slippage: float = 0.0005              # per side, on top of the spread
    default_spread: float = 0.002         # full spread used when a month was never sampled

    def to_dict(self):
        return asdict(self)


COSTS = {
    "zero": Costs("zero", fee=0.0, spread_mult=0.0, slippage=0.0),     # gross edge, before any cost
    "low": Costs("low", fee=0.0015, spread_mult=1.0, slippage=0.0),
    "base": Costs("base"),
    "high": Costs("high", fee=0.0025, spread_mult=2.0, slippage=0.0015),
}


@dataclass
class Trade:
    symbol: str
    entry_time: str
    exit_time: str
    entry_px: float
    exit_px: float
    qty: float
    net_ret: float           # per trade, after fees, spread and slippage
    pl: float                # dollars on EQUITY
    exit_reason: str
    signal: str = ""
    score: float = 0.0

    def to_dict(self):
        return asdict(self)


@dataclass
class Coin:
    """Everything about one coin the replay needs, as numpy arrays."""
    symbol: str
    ticks: np.ndarray            # tick times (int64 ns), every 5 minutes
    mid: np.ndarray              # mid at each tick (last minute close), nan if no trade yet
    half_spread: np.ndarray      # half spread at each tick (fraction)
    ok: np.ndarray               # live signal said enter
    score: np.ndarray
    why: list = field(default_factory=list)
    m_t: np.ndarray = None       # 1-minute bar times (ns) and o/l for the resting stop
    m_o: np.ndarray = None
    m_l: np.ndarray = None
    quote_half: np.ndarray = None  # the real (unstressed) half spread, for the live spread filter


def _utc(x):
    t = pd.Timestamp(x)
    return t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")


def _bars15(m1):
    """Completed 15-minute bars plus the two partial versions (first 5 and first 10 minutes) of each."""
    full = m1.resample("15min", label="left", closed="left").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"})
    off = (m1.index - m1.index.floor("15min")) < pd.Timedelta(minutes=5)
    p5 = m1[off].resample("15min", label="left", closed="left").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"})
    off10 = (m1.index - m1.index.floor("15min")) < pd.Timedelta(minutes=10)
    p10 = m1[off10].resample("15min", label="left", closed="left").agg(
        {"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"})
    return tuple(x.dropna(subset=["o"]).set_axis(x.dropna(subset=["o"]).index.as_unit("ns")) for x in (full, p5, p10))


def _records(df):
    return [{"o": o, "h": h, "l": l, "c": c, "v": v} for o, h, l, c, v in
            zip(df["o"].to_numpy(), df["h"].to_numpy(), df["l"].to_numpy(), df["c"].to_numpy(), df["v"].to_numpy())]


def precompute(symbol, m1, start, end, C, spreads=None, costs=None):
    """Run the live signal at every 5-minute tick in [start, end) for one coin. Pure per coin."""
    costs = costs or COSTS["base"]
    start, end = _utc(start), _utc(end)
    m1 = m1[(m1.index >= start - WINDOW - pd.Timedelta(hours=1)) & (m1.index < end)]
    m1.index = m1.index.as_unit("ns")          # all integer times below are nanoseconds
    ticks = pd.date_range(start, end, freq=TICK, inclusive="left").as_unit("ns")
    n = len(ticks)
    mid = np.full(n, np.nan)
    ok = np.zeros(n, bool)
    score = np.zeros(n)
    why = [""] * n
    hs = np.full(n, costs.default_spread / 2)
    if spreads is not None and len(spreads):
        per = ticks.tz_localize(None).to_period("M")
        sp = spreads.reindex(per.unique()).ffill().bfill()
        hs = per.map(sp.to_dict()).to_numpy(float) / 2
        hs = np.where(np.isnan(hs), costs.default_spread / 2, hs)
    raw = hs.copy()
    hs = hs * costs.spread_mult
    if m1.empty:
        return Coin(symbol, ticks.asi8, mid, hs, ok, score, why, np.array([], "int64"), np.array([]), np.array([]), raw)

    full, p5, p10 = _bars15(m1)
    rec_full = _records(full)
    f_idx = full.index.asi8
    partial = {5: (p5.index.asi8, _records(p5)), 10: (p10.index.asi8, _records(p10))}
    # mid at tick t = close of the last minute bar that finished by t (bar start <= t - 1min)
    m_t = m1.index.asi8
    m_c = m1["c"].to_numpy()
    pos = np.searchsorted(m_t, ticks.asi8 - 60_000_000_000, side="right") - 1
    mid = np.where(pos >= 0, m_c[np.clip(pos, 0, None)], np.nan)
    # last minute must be recent (the live quote is live); stale > 1h means no market
    stale = (pos < 0) | (ticks.asi8 - m_t[np.clip(pos, 0, None)] > 3_600_000_000_000)
    mid[stale] = np.nan

    w_ns = WINDOW.value
    for i, t in enumerate(ticks.asi8):
        if stale[i]:
            continue
        cur = t - (t % (15 * 60 * 1_000_000_000))       # start of the forming 15-minute bar
        lo = np.searchsorted(f_idx, t - w_ns, side="left")
        hi = np.searchsorted(f_idx, cur, side="left")    # completed bars start before `cur`
        window = rec_full[lo:hi]
        offset = (t - cur) // 60_000_000_000
        if offset in partial:
            pi, pr = partial[offset]
            j = np.searchsorted(pi, cur)
            if j < len(pi) and pi[j] == cur:
                window = window + [pr[j]]
        f = crypto.features(window, C)
        e, s, w = crypto.signal(f, C, None)
        if e:
            ok[i], score[i], why[i] = True, s, w
    return Coin(symbol, ticks.asi8, mid, hs, ok, score, why, m_t, m1["o"].to_numpy(), m1["l"].to_numpy(), raw)


def _exit(coin, k, fill, C, costs, check=True):
    """Life of a position bought at tick k at price `fill`. Returns (exit time ns, exit px, reason).

    Vectorised for speed; the tick exit it finds is confirmed with the live `crypto.exit_reason`.
    """
    n = len(coin.ticks)
    t0 = int(coin.ticks[k])
    stop = fill * (1 - C["crypto_stop_pct"])
    limit = stop * 0.99
    tp = fill * (1 + C["crypto_tp_pct"])
    hold = int(C["crypto_max_hold_hours"] * 3600 * 1e9)
    j_time = int(np.searchsorted(coin.ticks, t0 + hold, side="left"))       # first tick past the time stop
    js = np.arange(k + 1, min(j_time, n - 1) + 1)
    bid = coin.mid[js] * (1 - coin.half_spread[js])
    hit = ~np.isnan(bid) & ((bid >= tp) | (bid <= stop) | (coin.ticks[js] >= t0 + hold))
    if hit.any():
        jx = int(js[int(np.argmax(hit))])
        end_ns = int(coin.ticks[jx])
    else:
        jx, end_ns = None, int(coin.ticks[-1]) + 1
    # the resting stop-limit, minute by minute, until the tick exit
    a = int(np.searchsorted(coin.m_t, t0, side="left"))
    b = int(np.searchsorted(coin.m_t, end_ns, side="left"))
    if b > a:
        px = np.minimum(coin.m_o[a:b], stop)
        ok = (coin.m_l[a:b] <= stop) & (px >= limit)
        if ok.any():
            h = int(np.argmax(ok))
            return int(coin.m_t[a + h]) + 60_000_000_000, float(px[h]) * (1 - costs.slippage), "stop (resting order filled)"
    if jx is not None:
        b_px = coin.mid[jx] * (1 - coin.half_spread[jx])
        why = crypto.exit_reason(price=b_px, entry=fill, opened_at=pd.Timestamp(t0, tz="UTC"),
                                 now=pd.Timestamp(end_ns, tz="UTC"), C=C, news=None) if check else "exit"
        assert why, "replay exit disagrees with crypto.exit_reason"
        return end_ns, float(b_px) * (1 - costs.slippage), why
    last = n - 1
    while last > k and np.isnan(coin.mid[last]):
        last -= 1
    return int(coin.ticks[last]), float(coin.mid[last] * (1 - coin.half_spread[last])) * (1 - costs.slippage), "window end"


def simulate(coins, C, costs=None, equity=EQUITY):
    """Portfolio replay across coins (the precomputed live signals). Returns [Trade]."""
    costs = costs or COSTS["base"]
    by_sym = {c.symbol: c for c in coins}
    events = []                      # (tick ns, score, symbol, tick index)
    for c in coins:
        for i in np.flatnonzero(c.ok):
            events.append((int(c.ticks[i]), float(c.score[i]), c.symbol, int(i)))
    events.sort(key=lambda e: (e[0], -e[1]))
    open_pos = {}                    # symbol -> dict
    trades = []
    last_exit = {}
    entries_day = {}
    realized_day = {}
    cooldown = pd.Timedelta(hours=C["crypto_cooldown_hours"]).value
    i = 0
    while i < len(events):
        t = events[i][0]
        batch = []
        while i < len(events) and events[i][0] == t:
            batch.append(events[i])
            i += 1
        # exits that happened by this tick
        for s in [s for s, p in open_pos.items() if p["exit_ns"] <= t]:
            p = open_pos.pop(s)
            last_exit[s] = p["exit_ns"]
        day = pd.Timestamp(t, tz="UTC").tz_convert(ET).date()
        held = [{"asset_class": "crypto", "symbol": crypto.flat(s), "market_value": p["qty"] * p["fill"]}
                for s, p in open_pos.items()]
        unreal = 0.0
        for s, p in open_pos.items():
            c = by_sym[s]
            k = np.searchsorted(c.ticks, t)
            m = c.mid[min(k, len(c.mid) - 1)]
            if not np.isnan(m):
                unreal += crypto.net_pl(p["fill"], m * (1 - c.half_spread[min(k, len(c.mid) - 1)]), p["qty"])
        day_pl = realized_day.get(day, 0.0) + unreal
        account = {"equity": equity, "non_marginable_buying_power": equity}
        for t_ns, sc, sym, k in sorted(batch, key=lambda e: -e[1]):
            if sym in open_pos or (sym in last_exit and t - last_exit[sym] < cooldown):
                continue
            c = by_sym[sym]
            if np.isnan(c.mid[k]):
                continue
            spread = 2 * c.quote_half[k]              # the filter sees the real quote
            if spread > C["crypto_max_spread_pct"]:
                continue
            ask = c.mid[k] * (1 + c.half_spread[k])
            qty, reason = crypto.size_crypto(account=account, positions=held, entries_today=entries_day.get(day, 0),
                                             price=ask, C=C, day_pl=day_pl)
            if not qty:
                if reason != "no price":
                    break
                continue
            fill = ask * (1 + costs.slippage)
            ex_ns, ex_px, why = _exit(c, k, fill, C, costs)
            gross = (ex_px - fill) * qty
            fees = costs.fee * (fill + ex_px) * qty
            pl = gross - fees
            trades.append(Trade(sym, pd.Timestamp(t_ns, tz="UTC").isoformat(), pd.Timestamp(ex_ns, tz="UTC").isoformat(),
                                float(fill), float(ex_px), float(qty), float(pl / (fill * qty)), float(pl), why,
                                c.why[k], sc))
            open_pos[sym] = {"qty": qty, "fill": fill, "exit_ns": ex_ns}
            ex_day = pd.Timestamp(ex_ns, tz="UTC").tz_convert(ET).date()
            realized_day[ex_day] = realized_day.get(ex_day, 0.0) + pl
            entries_day[day] = entries_day.get(day, 0) + 1
            held = held + [{"asset_class": "crypto", "symbol": crypto.flat(sym), "market_value": qty * fill}]
    trades.sort(key=lambda x: x.entry_time)
    return trades


def random_entries(coins, trades, C, costs, draws, seed):
    """Mean net return per trade of random entries: same coins, same count, same exits and costs."""
    rng = np.random.default_rng(seed)
    by_sym = {c.symbol: c for c in coins}
    count = {}
    for t in trades:
        count[t.symbol] = count.get(t.symbol, 0) + 1
    means = []
    for _ in range(draws):
        rets = []
        for sym, n in count.items():
            c = by_sym[sym]
            valid = np.flatnonzero(~np.isnan(c.mid[:-1]) & (2 * c.quote_half[:-1] <= C["crypto_max_spread_pct"]))
            if not len(valid):
                continue
            for k in rng.choice(valid, size=n):
                fill = c.mid[k] * (1 + c.half_spread[k]) * (1 + costs.slippage)
                _, px, _ = _exit(c, int(k), fill, C, costs, check=False)
                rets.append((px - fill - costs.fee * (fill + px)) / fill)
        means.append(float(np.mean(rets)) if rets else 0.0)
    return np.array(means)
