# Suggested changes (not implemented)

[← Book index](index.md) · [What applies to claude_trade](applies-to-claude-trade.md)

Ordered by value for effort. None of these touch the paper-only guards, the endpoints, `BOUNDS`,
the hard limits in `agent/config.py`, or the crypto hard limits and `CRYPTO_BOUNDS` in
`agent/crypto.py`. New tunables would be clamped in code next to where they are used (as
`trader.py` already does for `max_slippage_pct`), so they can only make the system more
conservative than the current caps, never less. Claude agents still never place orders.

### 1. Measure before tuning: per-signal IC and outcome logging
Based on: [the fundamental law](fundamental-law.md), [alpha spanned vs orthogonal](alpha-spanned-vs-orthogonal.md).
- For every candidate the code evaluates (traded or not), journal the signal score, side, and the
  stock's return at fixed horizons (15, 45, 90 min; for crypto 1, 4, 24 h), plus SPY's (or BTC's)
  return over the same window. Residual return = stock return − β x market return.
- In `review-data`, compute per signal family (ORB, news by score bucket, crypto breakout, crypto
  news) the IC: the correlation between the signed score and the volatility-normalized residual
  return. Also report it per side (long vs short).
- Why: the Fundamental Law says this IC times the square root of breadth is our Sharpe. It is the
  only number that tells us whether a signal has skill, and it uses every candidate, not just the
  few trades.

### 2. Statistical honesty in the daily review
Based on: [performance metrics](performance-metrics.md), [data snooping and RAS](data-snooping-ras.md).
- Add to `review-data`: cumulative trade count per entry path, per-trade Sharpe with its standard
  error `sqrt((1 + SR²/2)/T)`, and a "trades needed" line. Example: detecting a per-trade Sharpe of
  0.1 at two standard errors needs about 400 trades.
- Add a parameter-change log (`journal/param-history.jsonl`: date, key, old, new, reason, trade
  count behind it) and count the number of distinct configurations tried, N.
- Rule changes for `REVIEW.md`:
  - No change to a parameter unless the path it affects has at least ~30 trades or ~200 logged
    candidates since its last change, unless it fixes a bug or a clear execution problem.
  - Write the hypothesis and the expected effect before making the change, then check it after
    the next N trades (pre-registration).
  - Report the Massart haircut `2 x sqrt(2 ln N / T)` next to any Sharpe claim, so the reviewer sees
    how much of an apparent edge could be tuning luck.
  - Prefer changes that can be checked counterfactually on logged candidates (thresholds like
    `min_rvol`, `news_min_score`) over changes that can't.
- Why: the 11-27 review raised `min_price` on one trade. The book's point is that daily tuning on
  tiny samples is a strategy search, and the search itself manufactures apparent edge.

### 3. Equal-risk, volatility-scaled sizing
Based on: [volatility estimation](volatility-estimation.md), [mean-variance optimization](mean-variance-optimization.md), [estimation error](estimation-error-and-regularization.md).
- Estimate each name's short-horizon volatility from 5-min bars (EWMA of squared returns, half-life
  of roughly an hour of bars, skipping the first 5 to 10 minutes after the open; crypto from
  15-min bars).
- Set the stop from volatility, `stop = clamp(k x σ_5min x sqrt(expected hold in bars), stop bounds)`,
  and keep the target as a multiple of the stop.
- Size so each trade risks the same fraction of equity: `qty = (risk_pct x equity) / (stop distance
  x price)`, then cap by the existing `position_pct`, gross exposure and buying-power limits.
  A starting `risk_pct` of 0.4% matches today's 20% x 2% at the median name.
- Same for crypto: DOGE and SOL are far more volatile than BTC, so equal notional is unequal risk.
  Size by volatility under the existing 5% per coin and 10% total caps.
- Why: the book's optimal allocation is in volatility units, proportional to each bet's Sharpe.
  Without evidence that some bets have higher Sharpe (see change 1), equal risk per bet is the
  shrunk, robust version. It also makes the reviewer's stop/target tuning meaningful across names.

### 4. Pre-trade cost and liquidity check
Based on: [transaction costs and market impact](transaction-costs-market-impact.md).
- The code already rejects entries on a wide spread or price drift (`max_spread_pct`,
  `max_slippage_pct`) and enters with live-quote limits. Extend that with a size-aware estimate.
- Before an entry, estimate cost = half the quoted spread + `k x σ_daily x sqrt(order $ / recent
  dollar volume)` and skip if the expected cost exceeds a fraction (say a quarter) of the target.
- Cap the order at a few percent of the last 15 minutes' dollar volume.
- Journal the estimate next to the realized slippage (signal price vs fill), and fit `k` from our
  own fills over time, as the book recommends, instead of guessing it.
- For crypto, show the break-even win rate in the review: with a 5% target, 2.5% stop and 0.5%
  round-trip fees, a trade wins +4.5% net and loses −3.0% net, so the break-even win rate is 40%
  before slippage on the stop-limit.
- Why: costs decide whether the predicted move is monetizable. The RETO fill is the live example.

### 5. Count correlated positions as one bet
Based on: [mean-variance optimization](mean-variance-optimization.md), [hedging](hedging.md), [statistical factor models](statistical-factor-models.md).
- Track an "effective number of bets" (the diversification term from Ch. 14) and net beta-dollars
  to SPY across open stock positions, using betas shrunk toward 1 per the hedging chapter.
- Add a soft rule: no new entry that pushes |net beta-dollars| above, say, 100% of equity, or that
  puts more than 2 open positions in the same sector ETF and direction. Clamp the new keys in code.
- Crypto: treat the sleeve as mostly one BTC bet. Either allow only one coin per BTC regime, or
  size the second coin so the pair's combined BTC-beta risk stays within the single-coin budget.
- Why: with correlation ρ between bets, adding positions stops raising Sharpe at around
  `s / sqrt(ρ)`. Five correlated longs are mostly one market bet with five sets of costs.

### 6. Drawdown-aware risk scaling (fractional Kelly with Grossman-Zhou)
Based on: [Kelly sizing and drawdown control](kelly-and-drawdown-control.md).
- Track the account's high-water mark (stocks and crypto separately) in `status.json`.
- Multiply the per-trade risk from change 3 by `max(0, 1 − (1 − D)/(1 − d))`, normalized so the
  multiplier is 1 at the high-water mark, with D around 10 to 15% for stocks. The multiplier is
  always ≤ 1, so it only ever reduces size below today's caps. The existing hard daily loss limits
  stay as they are.
- Once there are 50+ trades per path, show in the review a Kelly estimate with its uncertainty,
  and only as a ceiling, never as a reason to size up. Example of why: for the crypto bracket, a win
  rate of 45% gives a full-Kelly fraction about 2.5 times larger than a win rate of 42%. Parameter
  uncertainty dominates.
- Why: sizing over time drives long-run growth more than per-trade Sharpe does, and the book's
  drawdown-controlled Kelly is the principled form of the stop-trading-when-losing rule.

### 7. Attribution in the daily review
Based on: [performance attribution](performance-attribution.md).
- For each trade, split P/L into market (β x SPY or BTC move over the hold), residual, and costs
  (slippage plus fees).
- Weekly, compute the selection / diversification / sizing decomposition, split long vs short and
  by entry path. If sizing skill is ≤ 0, that supports keeping equal risk per bet (change 3) rather
  than letting the score boost size.
- Report attribution numbers with rough error bars and avoid conclusions from fewer than ~20 trades.
- Why: it separates "we had a good news call" from "the market went up while we were long," which
  is the question the reviewer is really asking.

### 8. Data and backtest hygiene
Based on: [backtesting hygiene](backtesting-hygiene.md), [returns and microstructure](returns-and-microstructure.md), [fundamental factor models](fundamental-factor-models.md) (winsorization).
- News: call age now counts from the headline's `created_at` (fixed after the 11-27 review). Two
  gaps remain: the EDGAR feed's timestamp is the Atom `updated` field, which can move when a filing
  is amended, so it should be checked against the filing's acceptance time; and any replay must
  use the time we *received* an item, not its stated time, since that is what we could have acted
  on. Journal both.
- Prices: compute breakouts and stops from quote mids or a short smoothed price rather than a
  single last trade, to avoid bid/ask bounce triggering entries. Express `breakout_buffer_pct` in
  spreads or in units of σ rather than a fixed 0.1%.
- Outliers: flag bars whose return exceeds about 8 times the median absolute 5-min return for that
  name, and journal them instead of trading on them (bad prints, halts).
- `research/event_backtest.py` and any future replay: use point-in-time universes (movers as of
  that morning, not today's list), the same entry code as production, our measured slippage, borrow
  constraints for shorts, and a fixed list of variants decided up front with the Massart haircut
  applied to the best one.

### Suggested order
Changes 1, 2 and 7 are measurement only and carry no trading risk, so they come first and make
every later change testable. Change 3 (equal-risk sizing) and change 4 (cost check) are the
largest expected improvements to live behavior. Changes 5, 6 and 8 follow once we have the
volatility and beta estimates from 3 and 5.

*Scope: this book only. Other books are under [docs/books](../README.md).*
