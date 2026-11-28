# Blending alpha signals

[Inside the Black Box](index.md)

This is the same problem as a portfolio manager weighing two analysts who disagree.

**Approaches:**
- **Linear:** a weighted sum of signals, with weights from regression or equal weights (when you
  don't trust any estimate) or equal-risk weights.
- **Nonlinear, conditional:** one signal switches another on. For example, value counts only when
  momentum agrees: if they disagree, there is no trade. Or the weights depend on outside variables
  such as volatility and correlation.
- **Nonlinear, rotation:** weight whichever signals have worked recently. This is trend following
  applied to the alphas themselves.
- **Machine learning:** this is where it tends to be more useful than in forecasting markets.
- **Don't blend:** build one portfolio per signal and allocate between the portfolios.

**Why bother:** almost any sensible combination of different ideas predicts better than one alone,
because each catches outcomes the other misses.

Blending produces one forecast per instrument. [Portfolio construction](portfolio-construction.md)
then sizes positions using that forecast plus [risk](risk-models.md) and
[cost](transaction-costs.md) inputs.

**For this agent:** both sleeves run momentum-style ideas, so there is little to blend. See
[agent: alpha](agent-alpha.md).

**Related:** [Conditioning variables](conditioning-variables.md) · [Portfolio construction](portfolio-construction.md) · [Mean reversion](mean-reversion.md)
