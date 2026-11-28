# Notes: *The Elements of Quantitative Investing* (G. Paleologo, 2025)

A distillation of the book's first principles and key results, in our own words, followed by an
evaluation of what applies to `claude_trade` (a small, single-account, flat-every-night paper day
trader with a long/short stock book and a long-only crypto sleeve) and a list of concrete changes we
could make. Nothing here has been implemented yet. Quotes are kept short; the book itself is not in
the repo.

The book is written for quant researchers and PMs at hedge funds running thousands of names. Most
of its machinery (fundamental and statistical factor models, factor-mimicking portfolios,
multi-period impact-aware optimization) is built for that scale. The value for us is less in the
machinery than in the habits of thought behind it, plus a handful of results that are directly
usable at our size: volatility-based sizing, honest Sharpe statistics, data-snooping haircuts,
cost-aware entry rules, beta-aware hedging, drawdown-controlled Kelly sizing, and selection versus
sizing attribution.

---

## Part 1. First principles

These are the recurring themes the author pulls together in the closing chapter, plus a few that
run through every chapter.

1. **"Theory is cheap."** The hard part is picking the simplest tool that answers a real question.
   Almost everything in the book is linear or quadratic, and the author argues that if an idea
   doesn't show promise in a toy model it won't rescue a complex one.
2. **Use legible methods.** Prefer established math whose behavior you can inspect and explain.
   A model you can read can be critiqued and improved; a black box can only be trusted or not.
3. **Model the error from the start.** Every estimate (expected returns, volatilities,
   correlations, betas, Sharpe ratios, attributions) has an error bar, and that error changes the
   right decision. Shrinkage, fractional Kelly, partial hedges and constraints are all ways of
   acting sensibly under estimation error.
4. **Justify heuristics from first principles.** Exponential weighting, shrinkage, single-period
   ("myopic") optimization and stop-losses all fall out of simple models. Knowing the model tells
   you when the heuristic stops working.
5. **Understand the mechanism of your edge.** Excess returns come from somewhere: bearing risk
   others won't, providing liquidity, being less funding-constrained, anticipating predictable
   flows, or having better information. A strategy should be able to say which one it is.
6. **Risk means volatility, measured honestly.** Volatility is estimable (fat tails still leave
   the variance finite), it is what portfolio construction needs, and it is the common language
   between the risk side and the alpha side.
7. **Backtest and production must be the same process.** Same data as of the decision time, same
   code, same cost model. Never use information in a backtest you could not have had live.
8. **Performance is skill times breadth, minus costs, sized for survival.** Sharpe depends on how
   predictive each bet is and how many independent bets you make; transaction costs decide
   whether the predicted edge is monetizable; position sizing over time decides long-run growth.

---

## Part 2. Key points by topic

### 2.1 The landscape (Ch. 1)
- We trade standardized, liquid contracts. Liquidity means you can trade at a useful size and
  horizon without costs eating the edge.
- Market participants: dealers and brokers on the sell side; indexers, hedgers, institutional
  managers, asset allocators, informed traders (hedge funds, prop firms) and retail on the buy
  side. Retail flow is, on average, uninformed and consistently unprofitable, which is why
  dealers pay for it.
- Sources of excess return: risk premia, liquidity provision, funding constraints of others,
  predictable flows (index rebalances are the canonical case), and information advantage.
  Accurate predictions often can't be exploited because of risk, borrow availability, or funding.
- The investment process has stages: data, then pre-trade models (risk, expected returns, costs),
  then portfolio construction (risk limits, signal aggregation, hedging), then post-trade
  (attribution, risk allocation over time).

### 2.2 Single-asset returns and volatility (Ch. 2)
- Use excess returns (over the cash rate). Log returns add over time; simple returns add across
  assets. The approximation between them is fine for daily or shorter horizons on equities and
  poor for long horizons or very volatile assets (crypto is closer to the poor end).
- Observed prices are noisy: bid/ask bounce makes consecutive price changes negatively correlated
  (the Roll model). A smoothed price is a better estimate of the "true" price than the last trade.
- Stylized facts: almost no autocorrelation in returns (except at microstructure time scales),
  heavy tails (tail index around 4), strong persistence in the size of returns (volatility
  clustering), and returns look more Gaussian at longer horizons.
- GARCH(1,1) captures much of this. The practically important insight: **GARCH is essentially an
  exponentially weighted moving average (EWMA) of squared returns plus a pull toward a long-run
  level.** Commercial risk models use EWMA with a shared half-life because it is simple and nearly
  as good.
- If you have intraday bars you can estimate today's volatility directly ("realized volatility");
  5-minute realized variance is a competitive default. Caveats: bid/ask noise, thinly traded names,
  the open's first minutes, and overnight gaps behave differently from intraday moves.
- The EWMA half-life should be short when volatility moves fast relative to measurement noise and
  long when it is stable; mean reversion in volatility argues for a longer memory.

### 2.3 What performance is (Ch. 3)
- The metrics are expected return, volatility, Sharpe ratio (and information ratio for the
  idiosyncratic part), and capacity.
- Sharpe scales with the square root of time. The standard error of an estimated Sharpe from T
  independent observations is about `sqrt((1 + SR^2/2) / T)`, per observation period. This is the
  single most useful number for judging a short track record.
- Cantelli's inequality gives a distribution-free bound on loss probability given a Sharpe ratio:
  much fatter than the Gaussian answer, and a sober reminder about tails.
- Capacity: Sharpe falls as you scale size, so the useful quantity is the largest P/L you can earn
  while keeping Sharpe above a floor.

### 2.4 Factor models (Ch. 4 to 7)
- Returns = alpha + loadings x factor returns + idiosyncratic returns. Covariance =
  `B Ωf Bᵀ + Ωε`. Factors explain co-movement; the idiosyncratic part is what's left.
- Alpha splits into **spanned** (explained by factor exposures, carries risk that doesn't
  diversify) and **orthogonal** (pure stock-specific, diversifies away with more names). Orthogonal
  alpha is "the golden currency" but rare; most apparent alpha is factor exposure in disguise.
- A portfolio's P/L decomposes into factor P/L plus idiosyncratic P/L. The same split decomposes
  risk, and the share of a group in total risk is its beta to the portfolio.
- The sample covariance of many assets over a short history is singular and makes optimizers
  produce absurd leverage. Structure (factors) or shrinkage is mandatory.
- Fundamental models (Barra-style): characteristics (industry, size, momentum, value, volatility,
  liquidity, crowding...) are loadings; cross-sectional regressions each period give factor
  returns. Key craft points: winsorize outliers with a robust median-based z-score and **log every
  winsorized point**, only use liquid names, shrink the factor covariance, update short-term
  volatility quickly when shocks arrive (half-life 10 to 20 days in daily models).
- Statistical models (PCA): use only returns; useful at short horizons where fundamentals don't
  matter. Sample eigenvalues are biased upward and should be shrunk; err on the side of more
  factors; volatilities change fast but correlations are fairly stable, so estimate them with
  different half-lives.
- Evaluating risk models: use QLIKE or MSE on variance forecasts, minimum-variance portfolio tests
  for the inverse covariance, turnover and beta-accuracy checks. R² is a poor model-selection
  metric.
- The "factor zoo": most published anomalies are weak, correlated with each other, untested
  against costs and borrow, or decayed after publication. The details of implementation are
  where the P/L lives.

### 2.5 Backtesting (Ch. 8)
- History is short, non-stationary, and reused for every idea we test. That makes data snooping
  the central risk.
- Data hygiene: know what each field means and its units; check provenance, completeness and
  vendor transformations; use point-in-time data; avoid survivorship bias; use split-adjusted
  prices only for returns, not as features; watch for leakage through timestamps (an off-by-one
  t versus t+1 is a classic false discovery).
- Process hygiene: have a theory before the test, pre-register the protocol and dataset, keep
  every variant reproducible, run the same code in backtest and production, include borrow costs,
  and calibrate the cost model to live fills rather than trusting a vendor model.
- K-fold cross-validation leaks information in time series. Walk-forward is closest to production
  and should always be part of validation, but neither handles testing many strategies at once.
- The author's **Rademacher Anti-Serum (RAS)**: run all candidate strategies walk-forward, then
  subtract a haircut from every strategy's Sharpe or IC. The haircut has a data-snooping term (how
  well your set of strategies can fit random ±1 noise; it grows with the number of *independent*
  variants tried and shrinks when variants are correlated) and an estimation term (shrinks like
  `1/sqrt(T)`). A simple upper bound on the snooping term is Massart's `sqrt(2 ln N / T)`. In the
  author's tests the bound produced no false positives, and few published equity anomalies survive
  it outside the US.

### 2.6 Portfolio construction (Ch. 9 and 10)
- Mean-variance optimization is a local approximation to any sensible utility, and the first two
  moments are about all we can estimate. The optimal portfolio is proportional to
  (inverse covariance) x (expected returns).
- In volatility units: **optimal dollar volatility per asset ≈ (inverse correlation) x (asset
  Sharpe)**. For uncorrelated bets, risk is allocated in proportion to each bet's Sharpe.
- Getting the absolute size of alphas wrong doesn't matter if you have a volatility target and the
  relative alphas are right.
- With correlated assets, Sharpe saturates: if all bets have the same Sharpe s and pairwise
  correlation ρ, portfolio Sharpe tops out near `s / sqrt(ρ)` no matter how many you add. Only
  dispersion in the bets' Sharpe ratios keeps adding value.
- **Fundamental Law:** IR ≈ IC x sqrt(number of independent bets per year). IC is the correlation
  between your standardized forecasts and the standardized (idiosyncratic) outcomes. Small ICs
  (0.02 to 0.05) are normal for good signals.
- Portfolios from sorts (equal-weight top and bottom buckets) are inefficient: they ignore
  volatility, ignore signal strength, carry unintended factor exposure, and churn at the bucket
  edges.
- Naïve MVO loses 10 to 50% of the theoretical Sharpe to estimation error. Constraints and
  penalties act as regularization: a norm penalty on weights is equivalent to assuming uncertain
  alphas, a missing factor, or uncertain correlations. Penalties are usually preferable to hard
  constraints because their price is explicit and they never become infeasible.
- Don't impose non-convex rules such as minimum position counts, minimum volatility or minimum
  gross size. If the optimal portfolio is small, "maybe it should stay small."

### 2.7 Transaction costs and market impact (Ch. 11)
- Cost = spread + temporary impact + permanent impact. For portfolio decisions spread and
  temporary impact dominate.
- Impact grows roughly with the **square root of participation**: unit cost ≈ k x σ x
  sqrt(Q / V), where Q is our size and V the market's volume over the trading window. This form is
  remarkably universal.
- With costs, the optimal policy is to trade partially toward the target, and to liquidate
  positions gradually (exponentially) when the signal is gone. Higher risk aversion means faster
  liquidation; higher costs mean slower.

### 2.8 Hedging (Ch. 12)
- The basic hedge ratio is the portfolio's beta to the hedge instrument; hedging improves Sharpe by
  `1 / sqrt(1 - ρ²)`.
- **Betas are estimated with error, and a full hedge with noisy betas can increase risk.** The
  optimal hedge is the estimated beta hedge shrunk by roughly `1 - (beta error variance /
  estimated beta²)`. Concentrated portfolios need more shrinkage; if betas are mostly noise, don't
  hedge.
- Factors with positive expected return are not free to hedge away.

### 2.9 Risk over time: Kelly and drawdowns (Ch. 13)
- Single-period Sharpe measures skill, not the long-run outcome. Sizing over time decides growth:
  a constant *fraction* of capital (not constant dollars) maximizes long-run growth.
- Kelly: invest a fraction ≈ `μ / σ²` of capital, equivalently target a dollar-volatility to
  capital ratio equal to the Sharpe ratio. For a binary bet, `x = p / loss − q / win`.
- Full Kelly has brutal drawdowns, and parameter uncertainty always pushes the right fraction
  lower. Fractional Kelly (a constant vol/capital ratio well below full Kelly) is what sensible
  investors end up doing anyway.
- **Grossman-Zhou drawdown control:** scale the Kelly fraction by `1 − (1 − D) / (1 − d)` where d is
  the current drawdown from the high-water mark and D the maximum tolerated drawdown. Exposure
  shrinks linearly as the drawdown deepens, reaching zero at D. This is a continuous version of a
  stop-loss. It guarantees the drawdown limit at some cost to Sharpe, since varying volatility
  independently of edge lowers Sharpe.

### 2.10 Attribution (Ch. 14)
- Split P/L into trading P/L (intraday, from flat-to-flat activity), factor P/L and idiosyncratic
  P/L. Attributions are estimates with standard errors; report the error bars.
- Exposure is not beta: cutting a factor exposure to zero doesn't protect you if other exposures
  are correlated with it.
- **Selection versus sizing.** Per period, IR ≈ selection x diversification + sizing, where
  *selection* is the average of (volatility-normalized residual return x sign of position),
  *diversification* is the effective number of bets (`||vol-weighted positions||₁ /
  ||·||₂`), and *sizing* is the correlation between being right and having a bigger position.
  Most managers overestimate their sizing skill. If sizing skill is zero or negative, use equal
  risk per bet.
- Hit rate and win/loss ("slugging") ratios are intuitive but not tied to Sharpe; prefer the
  decomposition above.

---

## Part 3. What applies to `claude_trade`

Our situation in book terms: one account (~$100k paper), 5 stock positions at most, flat nightly,
holding periods of minutes to hours, signals from opening-range breakouts and Claude-scored news,
a daily Claude reviewer that tunes parameters, and a 10%-capped long-only crypto sleeve on 8
highly correlated coins with a 0.5% round-trip fee budget. One day of live history so far.

### Applies directly

| Idea | Why it fits us | Where it touches the code |
|---|---|---|
| Sharpe standard error and data-snooping haircuts | The reviewer tunes parameters daily on a handful of trades. That is the textbook setup for fitting noise. | `REVIEW.md`, `review-data` |
| Volatility-based sizing (equal risk per bet) | Every stock trade is 20% of equity with a fixed 2% stop, whether the name moves 1% a day or 15%. | `agent/risk.py` `size_entry`, `bracket_prices`; `agent/crypto.py` `size_crypto` |
| EWMA / realized volatility from 5-min bars | We already pull 5-min and 15-min bars; volatility is the one quantity we can estimate well. | `agent/strategy.py` `features`, `agent/crypto.py` `features` |
| Square-root impact and spread costs | The 11-27 RETO fill slipped 2% on a 20%-of-equity order in a thin name. Cost decides whether a 3-4% target is real. | `agent/trader.py` entry checks |
| Correlated bets aren't diversification | 5 longs in a risk-on tech morning, or 2 coins that are both BTC beta, are closer to one bet. | `size_entry`, `size_crypto` |
| Beta-aware exposure (shrunk betas) | Long/short book can carry large net market exposure by accident; crypto is almost entirely one factor. | new helper, journal fields |
| Fractional Kelly with drawdown control | We have hard daily loss limits but no smooth reduction of risk after a losing stretch. | sizing multiplier |
| Selection vs sizing attribution, residual vs market P/L | Tells the reviewer whether a day was skill or market beta, and whether varying size helps. | `review-data`, `REVIEW.md` |
| Backtest hygiene (point-in-time news, leakage, survivorship, same code) | News timestamps, mover lists and `research/event_backtest.py` are all leakage risks. | `agent/newswatch.py`, `research/` |
| Measure the IC of each signal | Every news call has a score and a direction; every ORB candidate has a score. That is a forecast we can correlate with what happened next. | journal, `review-data` |

### Applies in a reduced form

- **Factor model.** A full Barra-style or PCA model is overkill for 5 positions held for an hour.
  A two-factor version is enough: market (SPY, or QQQ for tech) and the stock's sector ETF, with
  betas from recent 5-min returns shrunk toward 1. For crypto, one factor (BTC) explains most of
  the variance; ETH/SOL/DOGE news calls only have alpha if the coin beats its BTC beta.
- **Signal aggregation.** The ORB score multiplies rvol, move size and a bias boost with arbitrary
  weights. The book's view is to convert each signal into a standardized expected return and add
  them. We can't fit that until we have IC estimates, so the first step is measurement.
- **Hedging.** We could neutralize net beta with SPY, but with noisy intraday betas and a small
  book the shrinkage formula will often say "hedge only part, or not at all." Monitoring beta and
  capping it is the practical version.
- **Capacity.** Irrelevant in dollars at $100k, but the same logic applies per name: in low-priced
  movers our order can be a meaningful share of 5-min volume.

### Does not apply (or not yet)

- **Full mean-variance optimization.** With 5 slots, binary signals and a few dozen trades, the
  estimation error in expected returns and correlations would swamp any gain. The book's own
  results (shrinkage toward equal risk, penalties, constraints as regularizers) point to simple
  equal-risk sizing as the right starting point at our scale.
- **Fundamental factors** (value, quality, size, etc.). They move over months; our holding period
  is minutes to hours.
- **Factor-mimicking portfolios, PCA turnover control, model linking, currency rebasing.** These
  are for books of thousands of names across regions.
- **Multi-period impact-aware optimization.** We are flat every night and trade small relative to
  liquid names. A pre-trade cost check is enough.
- **Centralized vs decentralized aggregation.** Our stock and crypto sleeves are separate books;
  the book's result suggests that's fine as long as costs don't dominate.
- **Full RAS.** It needs a walk-forward return series for every variant tried. We can get most of
  the benefit from the Massart bound and from limiting how many variants we try.
- **Paper fills.** The book assumes real fills. Alpaca paper fills are optimistic (no queue, no real
  impact), so any edge measured on paper should be discounted for costs we don't observe.

---

## Part 4. Suggested changes (not implemented)

Ordered by value for effort. None of these touch the paper-only guards, the endpoints, `BOUNDS`,
the hard limits in `agent/config.py`, or the crypto hard limits and `CRYPTO_BOUNDS` in
`agent/crypto.py`. New tunables would be clamped in code next to where they are used (as
`trader.py` already does for `max_slippage_pct`), so they can only make the system more
conservative than the current caps, never less. Claude agents still never place orders.

### 1. Measure before tuning: per-signal IC and outcome logging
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
- Track an "effective number of bets" (the diversification term from Ch. 14) and net beta-dollars
  to SPY across open stock positions, using betas shrunk toward 1 per the hedging chapter.
- Add a soft rule: no new entry that pushes |net beta-dollars| above, say, 100% of equity, or that
  puts more than 2 open positions in the same sector ETF and direction. Clamp the new keys in code.
- Crypto: treat the sleeve as mostly one BTC bet. Either allow only one coin per BTC regime, or
  size the second coin so the pair's combined BTC-beta risk stays within the single-coin budget.
- Why: with correlation ρ between bets, adding positions stops raising Sharpe at around
  `s / sqrt(ρ)`. Five correlated longs are mostly one market bet with five sets of costs.

### 6. Drawdown-aware risk scaling (fractional Kelly with Grossman-Zhou)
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
- For each trade, split P/L into market (β x SPY or BTC move over the hold), residual, and costs
  (slippage plus fees).
- Weekly, compute the selection / diversification / sizing decomposition, split long vs short and
  by entry path. If sizing skill is ≤ 0, that supports keeping equal risk per bet (change 3) rather
  than letting the score boost size.
- Report attribution numbers with rough error bars and avoid conclusions from fewer than ~20 trades.
- Why: it separates "we had a good news call" from "the market went up while we were long," which
  is the question the reviewer is really asking.

### 8. Data and backtest hygiene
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

---

*Scope note: this document covers only Paleologo's book. Other sources (videos, community strategy
lists) are evaluated separately.*
