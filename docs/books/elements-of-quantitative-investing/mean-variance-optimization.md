# Mean-variance optimization

[← Book index](index.md) · Ch. 9

**In one line:** Hold positions proportional to inverse covariance times expected returns; in volatility units, risk per bet is proportional to its Sharpe, adjusted for correlation.

## Key points
- MVO is a local quadratic approximation to any sensible utility; "the first two moments should be enough for everybody" because higher moments can't be estimated.
- Solution: `w ∝ Ω⁻¹ α`, scaled to the volatility budget. The absolute size of alphas doesn't matter given a volatility target, only their relative sizes.
- In volatility units: optimal dollar volatility per asset ≈ inverse correlation matrix x asset Sharpe ratios. For uncorrelated bets, allocate risk in proportion to each bet's Sharpe.
- **Correlation caps diversification:** with equal Sharpe s and pairwise correlation ρ, portfolio Sharpe tends to `s / sqrt(ρ)` however many assets you add. Only dispersion in Sharpe keeps adding value.
- Trading factors uses factor-mimicking portfolios (min idiosyncratic risk with unit exposure). Portfolios from sorts (equal-weight top/bottom buckets) are inefficient: they ignore volatility, signal strength and other exposures, and churn.
- Under ideal conditions, combining signals centrally or combining separately optimized portfolios gives the same result.

## For claude_trade
With 5 slots and binary signals, full MVO isn't worth it, but its volatility-unit form says equal risk per bet when we can't tell bets apart, and fewer correlated bets. See changes 3 and 5 in [suggested changes](suggested-changes.md).

## Related
[Estimation error and regularization](estimation-error-and-regularization.md) · [The fundamental law of active management](fundamental-law.md) · [Factor models](factor-models.md) · [Kelly sizing and drawdown control](kelly-and-drawdown-control.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
