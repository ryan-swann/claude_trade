# Hedging

[← Book index](index.md) · Ch. 12

**In one line:** Hedge by beta, but betas are estimated with error, so the right hedge is a shrunk one, and sometimes none.

## Key points
- Single-instrument hedge: short beta x core in the hedge asset. Sharpe improves by `1 / sqrt(1 − ρ²)`.
- Factor hedging with factor-mimicking portfolios adds idiosyncratic risk and gives up the factors' expected returns, so the optimal hedge is less than full neutralization.
- **Noisy betas:** a full hedge with estimated betas can raise risk when beta error variance exceeds the beta-explained variance. Optimal shrinkage ≈ `1 − (portfolio beta error variance / estimated portfolio beta²)`, floored at zero. Concentrated portfolios need more shrinkage, because beta errors average out across many names.
- If betas are mostly noise, the formula says not to hedge, which is the correct answer.
- The same logic builds tradeable proxies for non-tradeable time series, with beta error acting as a regularizer.

## For claude_trade
Rather than placing SPY hedges, monitor net beta-dollars with betas shrunk toward 1 and cap it, and treat crypto as one BTC bet. See change 5 in [suggested changes](suggested-changes.md#5-count-correlated-positions-as-one-bet).

## Related
[Factor models](factor-models.md) · [Alpha spanned vs orthogonal](alpha-spanned-vs-orthogonal.md) · [Estimation error and regularization](estimation-error-and-regularization.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
