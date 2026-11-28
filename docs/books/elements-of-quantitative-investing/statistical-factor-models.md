# Statistical factor models

[← Book index](index.md) · Ch. 7

**In one line:** PCA builds a factor model from returns alone, which is handy at short horizons and in data-poor markets.

## Key points
- Both loadings and factor returns are estimated from returns via PCA/SVD. Useful as a complement to fundamental models, where characteristics are missing, and at 1-5 minute time scales.
- Sample eigenvalues of the factor directions are biased upward and should be shrunk; err on the side of more factors (too few understates risk badly; too many costs little).
- Practical recipe: time-weight observations, normalize returns by idiosyncratic volatility, run a two-stage PCA with a short half-life for volatilities and a long one for correlations.
- Production issues: eigenvector sign flips and turnover, changing universes, imputing loadings for new names.
- First factor is the market; later ones need interpretation via clustering or regression on known characteristics.

## For claude_trade
For the crypto sleeve, the first principal component (roughly BTC) explains most of the variance across our 8 coins. That alone justifies treating the sleeve as mostly one bet. See change 5 in [suggested changes](suggested-changes.md#5-count-correlated-positions-as-one-bet).

## Related
[Factor models](factor-models.md) · [Fundamental factor models](fundamental-factor-models.md) · [Evaluating risk models](evaluating-risk-models.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
