# Agent: execution

[Inside the Black Box](index.md) › [How the book applies to this agent](applies-to-agent.md)

**What the book says:** see [execution](execution.md), [adverse selection](adverse-selection.md)
and [high-speed trading](high-speed-trading.md).

**Findings:**
- The stock side matches the book's advice for momentum: marketable limits from the live quote,
  checks on drift and spread, cancellation when unfilled, and a smaller size when the price is worse.
- **Speed:** the news path takes about 20 s to poll and 30 to 95 s for the LLM, then waits for
  confirmation. We should never try to compete on the first seconds. Our edge, if there is one, is
  in *interpretation* and in the slower drift that follows, which the confirmation gate fits.
- Stops fill at market after they trigger, so a halt or gap can fill far past the stop.

**Suggestions:**
1. **Execution stats in the daily review:** entry fill rate, time to fill, share canceled as stale,
   and implementation shortfall by path and by price band. This shows whether `limit_cushion_pct` and
   `max_slippage_pct` are well set.
2. **Halt awareness:** skip names that halted for LULD in the last 15 minutes, since a stop can't
   protect them.
3. **Crypto maker exits** (see [agent: costs](agent-costs.md)).

Back to [agent overview](applies-to-agent.md) · [suggested changes](suggested-changes.md)

**Related:** [Agent: transaction costs](agent-costs.md) · [Agent: model risk and monitoring](agent-monitoring.md)
