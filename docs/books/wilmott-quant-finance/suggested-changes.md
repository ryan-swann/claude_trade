# Suggested changes (not implemented)

[Index](index.md) · Reasoning: [applies to the agent](applies-to-agent.md) · Overlaps:
[Paleologo notes](../elements-of-quantitative-investing/index.md)

These are ordered roughly by value per unit of effort. None of them touches the hard limits,
`BOUNDS`, `CRYPTO_BOUNDS`, `agent/alpaca.py` or the endpoints. None of them places option orders.

## 1. A volatility estimator, logged at every entry
- Add `agent/vol.py` with EWMA and Garman–Klass (or Parkinson) estimators. It should use the bars
  we already fetch: 5-minute bars plus a few days of daily bars for stocks, and 15-minute bars for
  crypto. See [volatility estimation](volatility-estimation.md).
- Journal `sigma_daily`, and sigma over the expected hold, with every entry and exit.
- No trading behavior changes. Changes 2–5 build on this.

## 2. Random-walk baselines in the daily review
- For each trade, use the entry sigma to compute two baselines with no edge: the chance of hitting
  target before stop, `s/(s+t)` (or a quick simulation that includes the time stop and the
  flatten), and the expected time to exit.
- Report edge as the actual hit rate minus the baseline, for each path (ORB, news, crypto), with a
  standard error. Also report which exits fired against what the baseline predicted.
- Add a rule to `REVIEW.md`: change no parameter unless the evidence clears about two standard
  errors, or the change fixes a clear mechanical fault in code (like the RETO slippage). Paleologo
  makes the same point about statistical honesty. See
  [applies to the agent](applies-to-agent.md#a-days-pl-is-mostly-noise).

## 3. Volatility-scaled stops, targets and time stops
- Set the stop and target as multiples of sigma over the expected hold, for example a 1.0 σ stop
  and a 2.0 σ target. Clamp both to the existing `BOUNDS` and `CRYPTO_BOUNDS`.
- Check that news targets are reachable within `news_max_hold_min`. If they aren't, lengthen the
  hold (it is capped at 240 minutes) or lower the target.
- For crypto, set `crypto_max_hold_hours` from the bracket's expected time to resolve, which is
  about 1.4 days for BTC at current settings. Alternatively, tighten the bracket. Check the fee
  break-even for each coin.

## 4. Equal-risk sizing with a fractional-Kelly ceiling
- Size each trade to risk the same share of equity: `qty = risk_budget / stop distance`, with
  `position_pct` kept as the cap. Paleologo suggests the same.
- After a few hundred trades per path, compute Kelly from the measured win rates and payoffs. Use
  half Kelly or less, and only as an upper bound on `risk_budget`. See
  [Kelly criterion](kelly-criterion.md#over-betting).
- Later, scale `risk_budget` with signal strength, but only for signal buckets whose measured edge
  is positive.

## 5. A pre-entry crash test for the whole book
- Before each entry, compute the worst-case loss for the book plus the new position under two
  shocks:
  - SPY ±3% (BTC ±10% for crypto), applied through each name's crash coefficient `kappa`. Fit
    `kappa` nightly on the 20–40 largest index days in a year of daily bars. For names without
    that history, fall back to beta, or to 1.5. See [crash risk](crash-risk.md#crash-coefficients).
  - A gap through each position's stop, for example 3× the stop distance for names that halted
    recently or have very high relative volume.
- Block the entry if that worst case exceeds a tunable share (say 75%) of the 4% daily loss limit.
  This is a new, tighter check inside the hard limit, and the limit itself does not change.
- Treat the crypto sleeve as one bet. Paleologo's "count correlated positions as one" is the same
  idea.

## 6. Read option-implied information (read-only)
- Premarket: for watchlist names with listed options, fetch Alpaca's option chain snapshot
  (implied vol and greeks; check which data feed our plan includes). Add these to
  `premarket/<date>.json`:
  - ATM implied vol,
  - the event's implied move (from the nearest straddle),
  - 25-delta put-minus-call skew,
  - implied vol against 20-day realized vol.
- Have the `PREMARKET.md` analyst weigh how far each name has moved against its implied move.
- On event days, use implied vol (shrunk toward realized) as the sizing sigma.
- Log the VIX (or a proxy) and IBIT implied vol daily. The review can then test whether results
  depend on the volatility regime before anything is scaled by it. See
  [implied volatility](implied-volatility.md#reading-markets-with-implied-volatility).

## 7. Crypto stop robustness
- Journal how far fills of the resting stop-limit and the code-side stop land from the stop price.
- If fills gap through the 1% limit band, test a wider band, or a fallback to a stop-market order
  after N minutes unfilled. Have a person review that code change. See
  [applies to the agent](applies-to-agent.md#correlation-and-crashes).

## 8. Liquidity-aware size
- Cap order size at a small fraction of recent per-minute dollar volume, alongside the existing
  spread checks. That stops a RETO-style fill, where a 20%-of-equity order in a thin $5 name filled
  2% above the signal. See [blow-ups](blow-ups.md). Paleologo's cost model covers this more fully.

## Suggested order
1. Changes 1 and 2 first. They measure, without changing behavior.
2. Then change 8, which is cheap and guards against a failure we have already seen.
3. Then 3 and 4, which change sizing and brackets using those measurements.
4. Then 5, the crash test for the whole book.
5. Then 6, which needs the most new plumbing.
6. Change 7 whenever the stop-slippage data calls for it.
