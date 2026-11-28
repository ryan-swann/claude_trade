# Mean reversion

[Inside the Black Box](index.md)

**Idea:** prices oscillate around a centre of gravity, so a large enough deviation tends to come
back.

**Why it might work:**
- temporary liquidity imbalances, such as index buying after an addition to the S&P 500;
- participants who can't see each other's orders overshoot together.

**Statistical arbitrage** is the relative version: similar stocks that diverge are expected to
converge (Merrill Lynch vs Schwab, Exxon vs Chevron). It made "is A cheap *relative to* B?" the
standard question.

**What to expect:**
- You are paid to provide liquidity. You are also betting against momentum, which carries
  **[adverse selection](adverse-selection.md)**: the big divergences are sometimes real
  information, and then you are "picking up nickels in front of a steamroller".
- Slippage can work in your favour, and it pairs with [passive execution](execution.md).
- Relative versions suffer when relationships break in a
  [regime change](quant-risks.md#regime-change).

Reversion tends to work on shorter horizons than [trend](trend-following.md). Trend and
reversion also tend to do well in different regimes, which makes them natural partners in a
[blend](signal-blending.md).

**For this agent:** neither sleeve uses mean reversion today. See
[agent: alpha](agent-alpha.md).

**Related:** [Trend following (momentum)](trend-following.md) · [Adverse selection](adverse-selection.md) · [Blending alpha signals](signal-blending.md)
