# Agent: transaction costs

[Inside the Black Box](index.md) › [How the book applies to this agent](applies-to-agent.md)

**What the book says:** see [transaction costs](transaction-costs.md) and
[testing assumptions](testing-assumptions.md).

**Findings:**
- **Stocks:** no estimate of the cost of a trade, so no check that it clears its cost. That's fine
  on liquid names with a 4% target. On news trades (3% target, 45 minutes) and on small caps with
  wide or stale IEX quotes, costs are a large share of the expected edge. RETO on 11-27 slipped 2%
  against a 4% target.
- **Crypto:** does what the book recommends. The fee is part of the hurdle, and P/L is net of fees.
- **Neither side** records realised costs per trade, so there is nothing to fit a cost model to.

**Suggestions:**
1. **Log implementation shortfall** on every fill: (fill − decision price) / decision price, split
   into the drift before the order and the fill against the live quote. `enter()` already records
   `signal_price`, `ref` and `limit`. Do the same for exits, especially stop fills.
2. **A piecewise-linear stock cost model:** half the spread, plus a slippage term scaled by
   volatility, plus an impact term scaled by order size / average daily dollar volume. Fit it after
   about 50 fills. Until then use a conservative flat estimate (0.15% per side for large caps, 0.5%
   for small caps).
3. **A cost gate:** skip a stock entry when the estimated round-trip cost is more than the target
   divided by 3, mirroring crypto's `MIN_TP_FEE_MULT`. Add it as a new tunable with its own bound.
4. **Crypto maker exits:** rest the target as a GTC limit (0.15% maker fee) instead of a market sell
   by the code (0.25% taker). That saves about 0.10% per winning trade, about 20% of the 0.50% fee
   budget. The fee constants stay as they are.

Back to [agent overview](applies-to-agent.md) · [suggested changes](suggested-changes.md)

**Related:** [Agent: execution](agent-execution.md) · [Agent: research process (the biggest gap)](agent-research.md)
