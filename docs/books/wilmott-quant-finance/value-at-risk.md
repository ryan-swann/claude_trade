# Value at risk

[Index](index.md) · Chapter 22 · Related: [crash risk](crash-risk.md),
[portfolio theory](portfolio-theory.md), [blow-ups](blow-ups.md)

## Definition
Value at risk (VaR) is the loss that will not be exceeded with confidence `c` (95%, 99%...) over a
horizon (a day for traders, longer for portfolios). The horizon should be long enough to sell the
positions in an orderly way.

## Single asset and portfolio
- One position: `VaR ≈ z_c * sigma * S * sqrt(dt)` times the holding, where `z_c` is the Normal
  quantile (2.33 at 99%).
- Over short horizons the drift can be ignored, because noise dominates (see
  [random walks](random-walks.md#the-square-root-of-time-rule)). Over long ones, use the *real*
  drift.
- A portfolio combines the volatilities through the correlation matrix.

## Non-linear positions
- With options, a Normal move in the stock gives a non-Normal change in value.
- A delta approximation works for small moves. A delta-gamma approximation is better, but the
  result is skewed.
- Positive gamma limits the downside; negative gamma limits the upside.
- The robust answer is full revaluation under simulation. See
  [Jensen's inequality](jensens-inequality.md).

## Simulation
- **Monte Carlo:** draw returns from a model, using real drift and not risk-neutral drift.
- **Historical bootstrap:** keep a "notebook" of past days, each page holding every asset's return
  on that date. Draw pages at random to build paths. This keeps fat tails and cross-correlation for
  free, but misses autocorrelation and assumes the past regime still applies.

## Tails and extreme value theory
- VaR assumes normal markets. Crashes have to be handled separately (see [crash risk](crash-risk.md)).
- "Throw Normal distributions away, their tails are far too thin." Extreme value theory (Fréchet
  distributions, peaks over a threshold with a generalized Pareto fit) models the tails directly.
- Example from the book: fitted on the annual maxima from 1960 to the day before October 19, 1987,
  the "50-year" fall came out at 24%. The crash the next day was 20.4%, when the biggest fall in
  the data had been 6.7%.

## Coherence
A sensible risk measure should be:
- **sub-additive** (two books combined are no riskier than the two separately),
- **monotonic**,
- **positively homogeneous** (double the book, double the risk),
- **translation invariant**.

Classical VaR fails sub-additivity.

## VaR as a performance measure
Paying traders on raw profit is like letting them toss coins with someone else's downside. A
return-to-risk measure (Sharpe, or return over VaR) rewards skill instead.
