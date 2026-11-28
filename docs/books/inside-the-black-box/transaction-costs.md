# Transaction cost models

[Inside the Black Box](index.md)

**First principle:** trade only to raise expected return or to cut risk, and only when the gain
beats the cost. Narang reports that successful quants lose 20 to 50% of their returns to costs.

### Components
- **Commissions and fees:** fixed, small and easy to model. Exchanges may pay a rebate for posting
  liquidity and charge for taking it, and a few do the reverse.
- **Slippage:** the move between the decision and the order reaching the market. It grows with
  delay and volatility, it is worst for [trend](trend-following.md) strategies (they chase), and it
  is worst of all for accurate short-term forecasts. It can be favourable for
  [mean reversion](mean-reversion.md).
- **Market impact:** your own demand for liquidity moves the price. It is small for small orders
  and grows faster than size. Slippage and impact are hard to separate after the fact.

### Model shapes
Flat, linear, piecewise-linear (a popular compromise) or quadratic in order size. A simple model is
fine if your trade sizes hardly vary. Estimate per instrument, and refit from your own fills.

### The asymmetry
- Underestimate costs and you over-trade and bleed. His example: a 55% hit rate on a one-cent edge
  loses money at one cent of cost per share.
- Overestimate and you hold positions too long.
- If you must err, overestimate.

The cost model only informs [portfolio construction](portfolio-construction.md). Minimising cost is
the job of [execution](execution.md).

**For this agent:** see [agent: costs](agent-costs.md).

**Related:** [Execution](execution.md) · [Portfolio construction](portfolio-construction.md) · [Agent: transaction costs](agent-costs.md)
