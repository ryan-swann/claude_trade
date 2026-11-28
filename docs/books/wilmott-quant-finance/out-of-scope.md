# Out of scope for us

[Index](index.md) · Related: [options basics](options-basics.md),
[applies to the agent](applies-to-agent.md#does-not-apply)

These parts of the book are covered here only briefly, because the agent trades neither options
nor fixed income.

## Exotic and multi-asset options (Ch. 11–13)
- Exotics are classified by time dependence, cash flows, path dependence, dimensionality, order
  and embedded decisions.
- Basket options and correlation. Section 12.10 introduces cointegration, which is covered in
  [portfolio theory](portfolio-theory.md#correlation-versus-cointegration).
- Barrier options: a payoff that knocks out at a level is very sensitive to volatility near that
  level. A stop-loss is a barrier too (see
  [applies to the agent](applies-to-agent.md#brackets-under-a-random-walk)).

## Fixed income and rates (Ch. 14–19)
Yield, duration, convexity, swaps, short-rate models (Vasicek, Hull & White, Ho & Lee), yield-curve
fitting, interest-rate derivatives, HJM and BGM.

## Credit (Ch. 23–24)
- The Merton model treats equity as a call on the firm's assets. That is one way to see why
  distressed small caps trade like lottery tickets.
- Also: default intensities, credit ratings, copulas, CDOs, RiskMetrics and CreditMetrics.

## Numerical methods (Ch. 27–30)
- Finite differences (explicit scheme, American exercise), Monte Carlo (Cholesky for correlated
  paths, Longstaff–Schwartz) and numerical integration (low-discrepancy sequences).
- One point carries over: simulations for speculation must use real drift, not risk-neutral drift.

## Technical analysis (Appendix B)
- Support and resistance, trendlines, moving averages, RSI, oscillators, Bollinger bands, chart
  patterns, candlesticks, point and figure, Elliott waves and Fibonacci, Gann, volume and open
  interest.
- Wilmott is skeptical throughout. He concedes some evidence for moving averages, and warns of
  survivorship bias ("the big losers tend to keep quiet").
- Our opening-range breakout and VWAP rules are technical rules too. See
  [applies to the agent](applies-to-agent.md#does-not-apply).
