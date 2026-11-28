# The investment process

[← Book index](index.md) · Ch. 1

**In one line:** Data feeds three pre-trade models (risk, expected returns, costs), which portfolio construction combines; post-trade analysis feeds back.

## Key points
- **Data:** prices and volumes, per-security characteristics, macro time series, and unstructured data (news, filings, transcripts). Turning unstructured data into structured signals takes the most human judgment.
- **Before the trade:** a risk model (volatility of any portfolio), expected-return signals (often many per asset), and a transaction-cost / market-impact model.
- **During the trade:** portfolio construction applies risk limits, aggregates signals into one forecast, and decides hedges.
- **After the trade:** performance attribution (what worked), and allocation of risk over time and leverage.
- The book is organized along this pipeline; each stage is a separate concern with separate tests.

## For claude_trade
Our pipeline maps cleanly: premarket/news collection is data, Claude scoring is signal extraction from unstructured data, `strategy.py`/`crypto.py` are signals, `risk.py` is construction, and the reviewer is attribution. The weak links are the missing risk and cost models. See [suggested changes](suggested-changes.md).

## Related
[Sources of excess returns](sources-of-excess-returns.md) · [Factor models](factor-models.md) · [Transaction costs and market impact](transaction-costs-market-impact.md) · [Performance attribution](performance-attribution.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
