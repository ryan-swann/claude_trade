# Transaction costs and market impact

[← Book index](index.md) · Ch. 11

**In one line:** Trading cost is spread plus impact, and impact grows roughly with the square root of how much of the volume you are.

## Key points
- Cost = spread cost + temporary impact (slippage during and just after execution) + permanent impact. Spread and temporary impact dominate for portfolio decisions.
- Impact = superposition of each trade's instantaneous effect decaying over time. Common forms: Almgren (power ~0.6 of participation), Kyle (linear), Obizhaeva-Wang (exponential decay), and the square-root law.
- **Square-root law:** unit cost ≈ k x σ x sqrt(Q / V), with Q our size and V the market's volume over the window. Dimensional arguments make this form nearly universal.
- With costs, plan trades over horizons and execute only the front part, re-optimizing as forecasts update. With quadratic costs the optimal policy moves partway toward a discounted "alpha-to-go" each period and liquidates exponentially when alpha is gone; higher costs slow both.
- Calibrate the cost model on your own live fills.

## For claude_trade
The RETO fill slipped 2% on a 20%-of-equity order in a thin name. A size-aware pre-trade cost check on top of the existing spread and drift checks, and a break-even win rate for crypto after fees, follow directly. See change 4 in [suggested changes](suggested-changes.md#4-pre-trade-cost-and-liquidity-check).

## Related
[Backtesting hygiene](backtesting-hygiene.md) · [Returns and microstructure](returns-and-microstructure.md) · [The investment process](investment-process.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
