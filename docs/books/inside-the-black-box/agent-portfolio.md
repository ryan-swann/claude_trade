# Agent: portfolio construction

[Inside the Black Box](index.md) › [How the book applies to this agent](applies-to-agent.md)

**What the book says:** see [portfolio construction](portfolio-construction.md) and
[optimizers](optimizers.md).

**Findings:**
- Equal dollars per position fits a forecast that only gives direction, and the book's case for
  equal weights (robust to bad data and to stretched "strong" signals) supports it.
- The real allocator is **first come, first served:** whichever signal fires on the earliest tick
  takes one of 5 slots and one of 12 entries, so better afternoon setups find no room. This is a
  decision tree nobody designed.
- An optimizer would be overkill and fragile for 5 intraday single-instrument bets.

**Suggestions:**
1. **Size by risk:** qty = risk budget (for example 0.4% of equity) ÷ stop distance, still capped by
   `position_pct` and the gross limit. Combined with
   [volatility stops](agent-alpha.md), every trade risks the same amount, which is the book's equal
   risk weighting without correlation estimates.
2. **Reserve capacity:** keep a slot (or some daily entries) for the news path or for after 11:00.
3. **Keep it rule-based.** Revisit an optimizer only if the agent ever runs relative bets.

Back to [agent overview](applies-to-agent.md) · [suggested changes](suggested-changes.md)

**Related:** [Agent: risk](agent-risk.md) · [Agent: alpha models](agent-alpha.md)
