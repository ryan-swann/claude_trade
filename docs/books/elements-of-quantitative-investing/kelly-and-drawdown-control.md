# Kelly sizing and drawdown control

[← Book index](index.md) · Ch. 13

**In one line:** Long-run growth comes from betting a constant fraction of capital; use a fraction of Kelly because parameters are uncertain, and shrink it as drawdowns deepen.

## Key points
- Single-period Sharpe measures skill, not lifetime outcome. A constant *fraction* of capital (not constant dollars, not buy-and-hold) maximizes long-run growth.
- **Kelly:** fraction ≈ `μ / σ²`, i.e. target dollar volatility / capital ≈ Sharpe. Expected growth ≈ SR²/2. For a binary bet, `x = p / loss − q / win`.
- Kelly grows fastest in the long run but has severe drawdowns. Parameter uncertainty always lowers the optimal fraction; overestimating Sharpe leads to ruin.
- **Fractional Kelly** (a constant vol/capital ratio below full Kelly) trades growth for safety. The book's view: sensible investors already do this without naming it.
- **Grossman-Zhou drawdown control:** scale the fraction by `1 − (1 − D)/(1 − d)`, with d the current drawdown from the high-water mark and D the maximum tolerated. Exposure falls linearly to zero at D, a continuous stop-loss. It guarantees the drawdown limit at some cost to Sharpe, since varying volatility independently of edge lowers Sharpe.
- All of this ignores transaction costs and must be checked by simulation.

## For claude_trade
Our daily loss limits are hard on/off switches; a Grossman-Zhou multiplier (always ≤ 1) would reduce size smoothly after a losing stretch. Kelly estimates from our trades should only ever be a ceiling. See change 6 in [suggested changes](suggested-changes.md#6-drawdown-aware-risk-scaling-fractional-kelly-with-grossman-zhou).

## Related
[Performance metrics](performance-metrics.md) · [Mean-variance optimization](mean-variance-optimization.md) · [Estimation error and regularization](estimation-error-and-regularization.md) · [Volatility estimation](volatility-estimation.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
