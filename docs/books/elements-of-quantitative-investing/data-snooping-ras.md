# Data snooping and the Rademacher Anti-Serum

[← Book index](index.md) · Ch. 8

**In one line:** Every variant you try borrows from the same short history; subtract a haircut from the best result that grows with how many independent variants you tried.

## Key points
- Simulation: with 5 years of daily data and 500 random predictors, about one in five cross-validated "best" signals passes a 1% significance test. Pure noise, selected, looks like skill.
- **RAS:** run every candidate strategy walk-forward. For each, true Sharpe (or IC) ≥ observed − data-snooping term − estimation term, simultaneously for all candidates with probability 1 − δ.
- The data-snooping term is twice the Rademacher complexity: how well the set of strategies can fit random ±1 noise. It rises with the number of *independent* variants and falls when variants are correlated (a thousand copies of one strategy cost nothing).
- A quick upper bound is Massart's `sqrt(2 ln N / T)`. The estimation term shrinks like `1 / sqrt(T)`.
- In the author's tests RAS gave no false positives; outside the US, almost no published equity anomaly survives it.

## For claude_trade
The daily reviewer changing up to 2 parameters a day is a strategy search. Counting configurations tried and showing the haircut next to any Sharpe claim is cheap. See change 2 in [suggested changes](suggested-changes.md#2-statistical-honesty-in-the-daily-review).

## Related
[Backtesting hygiene](backtesting-hygiene.md) · [Performance metrics](performance-metrics.md) · [The fundamental law of active management](fundamental-law.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
