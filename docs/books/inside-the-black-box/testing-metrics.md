# What makes a good model: testing metrics

[Inside the Black Box](index.md)

Narang illustrates these with his own S&P timing model, which he never traded.

- **Equity curve:** look for lumpiness and long idle stretches (his model sat out from 1989 to
  1995).
- **Average return and its variability.** He also measures "lumpiness", the share of return that
  comes from unusually good periods.
- **Worst drawdowns and recovery times.** A sample without bad periods hides risk (convertible
  arbitrage looked safe from 1990 to 1997, then 1998 happened). **Resample** the return sequence
  to see many possible paths rather than one.
- **Predictive power (R²):** an out-of-sample R² around 0.02 to 0.05 is excellent. Well above 0.15
  usually means a mistake.
- **Quantile study:** forward returns should rise *monotonically* from the weakest to the strongest
  signal bucket. If they don't, the profits may be an accident.
- **Hit rate:** winning trades or winning days, which shows how consistent the edge is.
- **Risk-adjusted ratios:** Sharpe, information ratio, Sterling, Calmar (return over worst
  drawdown) and Omega.
- **Fit with existing strategies:** compare results with and without the new idea, not only the
  correlation.
- **Time decay:** returns if entry is delayed by 1, 2, 3 or more periods. This shows how sensitive
  the strategy is to timing and how crowded it is. Analyst downgrades on MSFT in 2006 were mostly
  priced at the open, while his slow S&P model actually *improved* with a one-day delay, which was
  itself a warning sign.
- **Parameter sensitivity:** neighbouring parameter values should give similar results
  ([overfitting](overfitting.md)).

**For this agent:** the quantile study and time-decay test map directly onto the news path. See
[agent: research](agent-research.md).

**Related:** [Overfitting and parsimony](overfitting.md) · [Research: the scientific method](research-method.md) · [Agent: research process (the biggest gap)](agent-research.md)
