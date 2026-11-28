# Returns and microstructure

[← Book index](index.md) · Ch. 2

**In one line:** Model excess returns, know when log and simple returns differ, and remember that observed prices are noisy.

## Key points
- Use returns over the cash rate. Log returns add over time; simple returns add across assets. The approximation linking them is fine for equities at daily or shorter horizons and poor for long horizons or very volatile assets.
- Observed prices carry measurement error. Bid/ask bounce makes consecutive price changes negatively correlated (Roll model); a smoothed (EWMA / Kalman) price estimates the true price better than the last trade.
- Stylized facts: near-zero autocorrelation of returns except at microstructure time scales; heavy tails (tail index around 4, so variance is estimable but higher moments are shaky); strong persistence in the size of returns (volatility clustering); returns look more Gaussian at longer horizons.
- Intraday caveats: thinly traded names, the open's first minutes, and overnight gaps behave differently from mid-session moves. What price you could actually have traded at (bid, ask, mid) matters more the shorter the interval.

## For claude_trade
ORB breakouts and stops trigger on a single 5-min close. Using mids or a lightly smoothed price, and expressing the breakout buffer in spreads or volatility units, follows directly. See change 8 in [suggested changes](suggested-changes.md#8-data-and-backtest-hygiene).

## Related
[Volatility estimation](volatility-estimation.md) · [Backtesting hygiene](backtesting-hygiene.md) · [Transaction costs and market impact](transaction-costs-market-impact.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
