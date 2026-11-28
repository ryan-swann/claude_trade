# Execution

[Inside the Black Box](index.md)

**Goals:** completeness (own the portfolio you chose) and cheapness. The more you trade, the more
each saving matters, and the more paying for speed makes sense.

### Aggressive vs passive
- **Aggressive** orders (market orders, or limits that cross the spread) are certain to fill and pay
  for it, often a taker fee as well.
- **Passive** limits get a better price and sometimes a rebate, but they may not fill and they
  suffer [adverse selection](adverse-selection.md).
- **Middle path:** a limit inside the spread. It jumps the queue, caps the cost, and is less exposed
  to adverse selection.
- **Matching:** momentum strategies execute aggressively, mean reversion passively, and stronger or
  surer signals justify more urgency. Order-book imbalance (a "micro price") can tune how
  aggressive to be.

### Other levers
- **Order size:** slice big orders, because impact grows faster than size. The risk is the price
  moving while you wait.
- **Order types:** hidden and iceberg orders, market-on-close, stop-limit, fill-or-kill and
  good-till-canceled.
- **Routing:** venues differ in depth, fees and rebates. Dark pools hide large orders.
- **Footprint:** predictable order patterns get exploited.

### Measurement
Compare fills against the mid at decision time and against VWAP, remembering that your own volume
moves VWAP.

### Infrastructure
Build or buy. Direct market access adds 10 to 30 ms; colocation gets under a millisecond. It is
worth it only for latency-sensitive strategies ([high-speed trading](high-speed-trading.md)).

**For this agent:** see [agent: execution](agent-execution.md).

**Related:** [Adverse selection](adverse-selection.md) · [Transaction cost models](transaction-costs.md) · [High-speed and high-frequency trading](high-speed-trading.md) · [Agent: execution](agent-execution.md)
