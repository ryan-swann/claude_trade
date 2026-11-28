# Performance metrics

[← Book index](index.md) · Ch. 3

**In one line:** Expected return, volatility, Sharpe ratio and capacity, and the error bars that come with a short track record.

## Key points
- Returns (P/L over capital) are comparable across periods and sizes. Volatility is justified both empirically (it is estimable) and by mean-variance utility.
- **Sharpe ratio** = return / volatility; the information ratio uses idiosyncratic returns. Sharpe scales with the square root of time (x sqrt(251) to annualize daily).
- **Standard error** of an estimated Sharpe over T independent periods is about `sqrt((1 + SR²/2) / T)` in per-period units. Autocorrelation inflates naïve Sharpe.
- Cantelli's inequality bounds loss probability for any distribution given the Sharpe; the bound is far fatter than the Gaussian answer.
- Sharpe is a measure of skill per period, not of long-run outcome (see [Kelly](kelly-and-drawdown-control.md)).
- **Capacity:** Sharpe falls as size grows; capacity is the largest P/L you can earn while keeping Sharpe above an acceptable floor.

## For claude_trade
At about one trade a day per path, a per-trade Sharpe of 0.1 needs roughly 400 trades to be two standard errors from zero. The reviewer should see this number before tuning. See change 2 in [suggested changes](suggested-changes.md#2-statistical-honesty-in-the-daily-review).

## Related
[Data snooping and the Rademacher Anti-Serum](data-snooping-ras.md) · [The fundamental law of active management](fundamental-law.md) · [Kelly sizing and drawdown control](kelly-and-drawdown-control.md) · [Performance attribution](performance-attribution.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
