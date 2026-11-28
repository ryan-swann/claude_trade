# The fundamental law of active management

[← Book index](index.md) · Ch. 9

**In one line:** Information ratio ≈ information coefficient x square root of the number of independent bets.

## Key points
- IC is the correlation between standardized forecasts and standardized (idiosyncratic) outcomes: a measure of skill. Good signals have small ICs, around 0.02-0.05.
- Breadth is the number of independent bets per year. More names or more frequent forecasts help only if they stay independent and don't dilute IC.
- The squared IC equals the expected R² of a cross-sectional predictive regression, so annual IR ≈ IC x sqrt(n x T).
- The ex-post version (see [performance attribution](performance-attribution.md)) uses effective breadth, which counts unequal or correlated positions as fewer bets.

## For claude_trade
Every news call and ORB candidate already has a score and a side. Correlating that with the next 15-90 minutes of residual return gives an IC per signal family, using every candidate rather than just the few trades. See change 1 in [suggested changes](suggested-changes.md#1-measure-before-tuning-per-signal-ic-and-outcome-logging).

## Related
[Mean-variance optimization](mean-variance-optimization.md) · [Alpha spanned vs orthogonal](alpha-spanned-vs-orthogonal.md) · [Performance attribution](performance-attribution.md) · [Data snooping and the Rademacher Anti-Serum](data-snooping-ras.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
