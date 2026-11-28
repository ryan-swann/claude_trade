# Estimation error and regularization

[← Book index](index.md) · Ch. 10

**In one line:** Naïve optimizers amplify forecast error; constraints and penalties are regularizers that make portfolios robust to it.

## Key points
- With realistic errors in Sharpe forecasts or correlations, naïve MVO loses 10-50% of its theoretical Sharpe. High correlation makes it worse, since MVO then bets on small differences.
- Damage from alpha error scales with the covariance's condition number; uneven errors across volatilities (underestimating one by half) can cost half the Sharpe, while a uniform scale error costs nothing.
- Constraints worsen performance with perfect inputs but can improve it with noisy ones. Many robust formulations (uncertain alphas, robust alphas, a hidden factor, uncertain correlations, uncertain covariance) reduce to MVO plus a norm penalty on weights, which shrinks correlations and evens out variances.
- Prefer **penalties** to hard constraints when the trade-off has a clear price: the price is explicit, stable across runs, and the problem is always feasible.
- Avoid non-convex rules: maximum position counts (model costs instead), minimum idiosyncratic share, minimum volatility or minimum gross size. If the optimal portfolio is small, "maybe it should stay small."

## For claude_trade
Our hard caps (`position_pct`, gross exposure, daily loss) act as the regularizers. New rules should be convex and reduce risk, such as equal-risk sizing and concentration penalties, never minimum-size targets. See [suggested changes](suggested-changes.md).

## Related
[Mean-variance optimization](mean-variance-optimization.md) · [Hedging](hedging.md) · [Kelly sizing and drawdown control](kelly-and-drawdown-control.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
