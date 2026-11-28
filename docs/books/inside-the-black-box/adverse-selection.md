# Adverse selection

[Inside the Black Box](index.md)

**Definition:** bad outcomes that happen because the other side knows more than you do.

**Where it appears in the book:**
- **Passive orders** tend to fill when the price is about to move against you. Someone willing to
  cross the spread to trade with you may know something.
- **Mean reversion** bets against big moves, and the biggest ones are sometimes real information
  ("nickels in front of a steamroller").
- **The strongest momentum signals** come after the largest moves, so they are often late: the
  trend is old and near its reversal.
- **Pro-rata queues** have their own version: you fill when large opposite flow arrives.

**Defences:**
- Cap or equalise position sizes rather than sizing up the most extreme signals
  ([portfolio construction](portfolio-construction.md)).
- Get price improvement by joining or improving the quote.
- Cancel quickly.
- Prefer signals whose strength is proven to be monotonic in returns
  ([testing metrics](testing-metrics.md)).

**For this agent:** the opening-range breakout score ranks the most extended stocks highest. See
[agent: alpha](agent-alpha.md).

**Related:** [Execution](execution.md) · [Mean reversion](mean-reversion.md) · [Portfolio construction](portfolio-construction.md) · [Agent: alpha models](agent-alpha.md)
