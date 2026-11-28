# Factor models

[← Book index](index.md) · Ch. 4

**In one line:** Returns = alpha + loadings x factor returns + idiosyncratic noise; this one equation drives risk, construction, attribution and research.

## Key points
- Model: `r = α + B f + ε`. A few factors explain co-movement; the idiosyncratic part is independent across assets (or nearly so). Covariance = `B Ωf Bᵀ + Ωε`.
- Three readings: a graphical model (few factors drive many assets), a superposition of a few return patterns, and per-asset scalar products of loadings and factor returns.
- Uses: forecast and decompose portfolio volatility (factor vs idiosyncratic share, marginal contributions), feed portfolio construction (the structure makes the covariance invertible), attribute P/L, and separate risky factor returns from true alpha.
- The plain sample covariance of many assets over a short window is singular, which lets an optimizer find "riskless" portfolios that aren't. Structure or shrinkage is mandatory.
- Models are only identified up to rotation: the same risk forecasts can be presented with different factor definitions, which changes per-factor attributions but not totals.
- Three families: characteristic (fundamental), statistical (PCA), macroeconomic.

## For claude_trade
A full model is overkill for 5 positions held for an hour. A two-factor version (market plus sector ETF for stocks, BTC for crypto) gives most of the benefit. See [applies to claude_trade](applies-to-claude-trade.md#applies-in-a-reduced-form).

## Related
[Alpha spanned vs orthogonal](alpha-spanned-vs-orthogonal.md) · [Fundamental factor models](fundamental-factor-models.md) · [Statistical factor models](statistical-factor-models.md) · [Evaluating risk models](evaluating-risk-models.md) · [Hedging](hedging.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
