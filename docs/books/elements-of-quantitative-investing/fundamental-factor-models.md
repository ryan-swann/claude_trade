# Fundamental factor models

[← Book index](index.md) · Ch. 6

**In one line:** Barra-style models use firm characteristics as loadings and estimate factor returns by cross-sectional regression each period.

## Key points
- Steps: ingest and check data; choose a liquid estimation universe; winsorize outliers; build loadings from characteristics; regress returns on loadings each period (weighted by inverse idiosyncratic variance); estimate factor and idiosyncratic covariances over time.
- Craft points: shrink the factor covariance; add a short-term volatility update to react to shocks; correct for autocorrelation in factor returns; idiosyncratic returns can cluster and need off-diagonal terms.
- **Winsorization:** use a robust z-score (absolute log return over its recent median) with a threshold of roughly 5-10, keep genuine news jumps, and log every winsorized point for review.
- **The factor zoo:** market, country/industry, momentum, short-term reversal, value/quality, low beta/low vol, liquidity, crowding, size. Many published anomalies are false positives, mutually redundant, untested against costs and borrow, or decayed after publication. "It's the details that matter."

## For claude_trade
Fundamental factors move over months, so they don't fit our minutes-to-hours horizon. Short-term reversal and crowding are the two most relevant to intraday trading; the winsorization rule is directly reusable for bad-print detection. See [applies to claude_trade](applies-to-claude-trade.md#does-not-apply-or-not-yet).

## Related
[Factor models](factor-models.md) · [Statistical factor models](statistical-factor-models.md) · [Evaluating risk models](evaluating-risk-models.md) · [Backtesting hygiene](backtesting-hygiene.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
