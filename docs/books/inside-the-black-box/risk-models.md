# Risk models

[Inside the Black Box](index.md)

**First principle:** risk management is choosing and sizing exposures on purpose, not simply having
less risk.

Exposure to your alpha is the bet. Any other exposure that comes along with it is **risk**, because
you are not forecasting it and should not expect to be paid for it. Examples: market direction,
sector, company size, or a macro driver like oil that runs through many positions. An unconstrained
value model, for instance, quietly becomes a bet on technology stocks or on small caps.

**Limit the amount:**
- *Hard limits* (for example, at most 3% per position) are simple but arbitrary: why is 3.01% so
  much worse?
- *Penalty functions* let a position pass the limit only for a much stronger forecast, and the
  required forecast rises faster the further past the limit it goes.
- Risk is measured by volatility over time, or by how similarly instruments move (dispersion and
  correlation). Credit spreads and implied volatility are less common measures.
- Limits can apply to positions, groups, factor exposures (for example net market exposure within
  ±5%) and overall [leverage](leverage-and-sizing.md).

**Limit the type:** remove unintended exposures. Express "Chevron beats Exxon" as long CVX, short
XOM, not only long CVX.
- **Theory-driven factors** (market, sector, size, interest rates) are stable and easy to explain.
  Most quants use these, often from vendors.
- **Statistical factors** (PCA) adapt and can find unnamed drivers, but they can be fooled, they
  lag at [regime changes](quant-risks.md#regime-change), and they need a lot of data. Intraday
  data helps with that.
- Risk control can also be built into the alpha itself, for example forecasting stocks relative to
  their sector.

The goal is to see which exposures you actually hold, so that you take them on purpose.

**For this agent:** see [agent: risk](agent-risk.md).

**Related:** [Leverage, volatility targeting and Kelly](leverage-and-sizing.md) · [Portfolio construction](portfolio-construction.md) · [Agent: risk](agent-risk.md)
