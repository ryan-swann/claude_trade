# Performance attribution

[← Book index](index.md) · Ch. 4, 14

**In one line:** Split P/L into trading, factor and idiosyncratic parts with error bars, and split idiosyncratic skill into selection and sizing.

## Key points
- P/L = trading P/L (from intra-interval activity; for a flat-every-night trader this is most of it) + factor P/L + idiosyncratic P/L.
- Attributions are estimates: factor returns come from regressions, so report standard errors on factor and idiosyncratic P/L. Ignoring them creates paradoxes (factor portfolios with risk but no idiosyncratic P/L).
- Exposure is not beta: zero exposure to a factor doesn't protect you if your other exposures correlate with it. "Maximal attribution" rotates the model to assign as much P/L as possible to a chosen factor set.
- **Selection vs sizing:** per period, IR ≈ selection x diversification + sizing. Selection = average of (volatility-normalized residual return x sign of position). Diversification = effective number of bets, `||vol-weighted positions||₁ / ||·||₂`. Sizing = correlation between being right and having a larger position.
- Most managers overestimate their sizing skill. If it is zero or negative, use equal risk per position. Selection splits naturally into long and short.
- Hit rate and win/loss ratio are intuitive but not tied to Sharpe.

## For claude_trade
The daily review reports win rate and average win/loss. Splitting each trade into market, residual and cost, and running the selection/sizing decomposition weekly, says whether the edge is real and whether score-based sizing helps. See change 7 in [suggested changes](suggested-changes.md#7-attribution-in-the-daily-review).

## Related
[The fundamental law of active management](fundamental-law.md) · [Alpha spanned vs orthogonal](alpha-spanned-vs-orthogonal.md) · [Factor models](factor-models.md) · [Performance metrics](performance-metrics.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
