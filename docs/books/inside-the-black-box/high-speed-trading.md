# High-speed and high-frequency trading

[Inside the Black Box](index.md)

**Why speed matters:**
- *Passive orders:* queue position decides whether you get filled and how badly you are
  [adversely selected](adverse-selection.md).
- *Aggressive orders:* being first to a price limits slippage.
- *Cancellations:* you need to pull a stale quote before someone trades against it.

**Sources of delay:** the trader's own software and hardware, the broker's systems (direct market
access), distance to the exchange (colocation helps), and how fast market data arrives.

**What HFT firms do:** market making (contracted or not), arbitrage, and very short-term "fast
alpha". Their risk management is mostly about keeping inventory small and flat.

**The lesson for slower traders:** don't compete on the first seconds after public news. If slow
and passive, expect adverse selection. If slow and aggressive, expect slippage. Find an edge on a
horizon or in an interpretation where speed doesn't decide the result.

**For this agent:** see [agent: execution](agent-execution.md).

**Related:** [Execution](execution.md) · [Adverse selection](adverse-selection.md) · [Agent: execution](agent-execution.md)
