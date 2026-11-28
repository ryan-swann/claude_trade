# Evaluating risk models

[← Book index](index.md) · Ch. 5

**In one line:** Test a risk model against what you use it for: volatility forecasts, optimized portfolios, and secondary uses such as betas and turnover.

## Key points
- No single best model exists; choose metrics that match the use case.
- Volatility forecasts: use QLIKE or MSE of realized vs predicted variance; both rank forecasts correctly even with a noisy volatility proxy.
- Multivariate: test the production strategy under each model, random or worst-case portfolios, portfolios built from realized alphas, or the multivariate normal likelihood.
- Inverse covariance: minimum-variance portfolios (lower realized variance is better) and the Mahalanobis distance test.
- Ancillary: model-driven turnover and accuracy of predicted betas.
- R² of the cross-sectional regression is a poor model-selection metric: it can be gamed and is blind to rotations that break the covariance.

## For claude_trade
If we add volatility or beta estimates, check them with QLIKE on our own 5-min data before using them for sizing. See change 3 in [suggested changes](suggested-changes.md#3-equal-risk-volatility-scaled-sizing).

## Related
[Volatility estimation](volatility-estimation.md) · [Factor models](factor-models.md) · [Backtesting hygiene](backtesting-hygiene.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
