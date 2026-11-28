# Volatility estimation

[← Book index](index.md) · Ch. 2, 6

**In one line:** GARCH is essentially an exponentially weighted average of squared returns; with intraday bars you can measure today's volatility directly.

## Key points
- GARCH(1,1) captures volatility clustering and fat unconditional tails. Unrolled, its variance forecast is an EWMA of past squared returns plus a pull toward a long-run level. Commercial risk models use plain EWMA with a shared half-life because it is nearly as good and far simpler.
- The EWMA is the optimal filter for a simple state-space model: short half-life when volatility moves fast relative to measurement noise, longer when volatility is stable or mean-reverting.
- **Realized volatility:** sum of squared intraday returns. Uncentered estimates are fine; 5-minute sampling is a competitive default. Watch for bid/ask noise, thin names and the open.
- Volatility jumps between regimes faster than slow EWMAs react, so production models add a short-term update (half-life 10-20 days in daily models) to catch shocks quickly.
- Volatilities change fast; correlations are comparatively stable. Estimate them with different half-lives.

## For claude_trade
Volatility is the one quantity we can estimate well from the 5-min and 15-min bars we already pull, and it unlocks equal-risk sizing and volatility-based stops. See change 3 in [suggested changes](suggested-changes.md#3-equal-risk-volatility-scaled-sizing).

## Related
[Returns and microstructure](returns-and-microstructure.md) · [Performance metrics](performance-metrics.md) · [Factor models](factor-models.md) · [Kelly sizing and drawdown control](kelly-and-drawdown-control.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
