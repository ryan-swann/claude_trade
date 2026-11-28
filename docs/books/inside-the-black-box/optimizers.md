# Portfolio optimizers

[Inside the Black Box](index.md)

- **Mean-variance (Markowitz):** maximise return per unit of risk using expected returns,
  volatilities and correlations. Unconstrained, it tends to put everything into one name.
  Constraints and penalties make it practical, but too many constraints mean the constraints, not
  the optimizer, build the portfolio. An optimizer can even short a stock it forecasts to rise, to
  satisfy neutrality or to save costs (the "substitution effect").
- **Inputs are the weak point:** the alpha model supplies returns. Volatility can come from history
  or a GARCH-style forecast, since volatility clusters. **Correlations are unstable.** S&P vs Nikkei
  rolled between 0.01 and 0.66, while similar stocks such as XOM and CVX were steadier.
- **Black-Litterman** blends your views, weighted by your confidence, with historical estimates.
- **Grinold-Kahn factor portfolios:** simulate one portfolio per signal, then optimise the mix of
  those few return streams.
- **Resampled efficiency (Michaud):** Monte Carlo resampling to reduce sensitivity to estimation
  error. It only works if the history contains the bad days (leaving out 1987 and 2008 hides most
  of the tail).
- **Machine learning** search methods.

**Takeaway for a small intraday book:** an optimizer is overkill and fragile here. See
[portfolio construction](portfolio-construction.md).

**Related:** [Portfolio construction](portfolio-construction.md) · [Risk models](risk-models.md)
