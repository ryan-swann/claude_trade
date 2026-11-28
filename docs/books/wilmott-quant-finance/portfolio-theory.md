# Portfolio theory

[Index](index.md) · Chapters 12, 21 · Related: [value at risk](value-at-risk.md),
[crash risk](crash-risk.md), [Kelly criterion](kelly-criterion.md)

The theory assumes a single holding period, Normal returns, and assets described by drift,
volatility and correlation.

## Diversification
With N uncorrelated, equally weighted assets, portfolio volatility falls like `1/sqrt(N)` while the
expected return stays the average. The book's warning: "watch out for those market crashes when all
correlations become one". See [crash risk](crash-risk.md).

## Markowitz and the efficient frontier
- A portfolio is **efficient** if no other portfolio has more reward for the same risk, or less
  risk for the same reward. Where to sit on the frontier is a personal choice (utility, or the odds
  of beating a target return).
- Adding a risk-free asset turns the frontier into a straight line, the capital market line. The
  point where that line touches the frontier is the market portfolio.
- The model needs N expected returns, N volatilities and N(N−1)/2 correlations. "Only the
  volatilities are at all reliable."

## CAPM, beta and index models
- A stock's **beta** is its covariance with the market divided by the market's variance. In
  practice it is the slope of a regression of the stock's returns on the index.
- Single-index model: each return is alpha, plus beta times the index return, plus stock-specific
  noise. The noise diversifies away; the beta part (systematic risk) doesn't.
- Multi-index models add bond, currency or economic indices. More than three or four is rarely
  worth it: the fewer the parameters, the more robust the model.

## Correlation versus cointegration
- Two stocks can be highly correlated day to day and still drift apart for good. Others stay close
  together with any correlation at all.
- **Cointegration** asks whether some combination of the prices is *stationary*, meaning it has a
  constant mean and spread. A Dickey–Fuller test checks that.
- Uses: tracking an index with a few stocks, or pairs trading. It assumes much less than MPT does.
  In particular, it doesn't need volatilities and correlations to be stable.

## Performance measures
- **Sharpe ratio:** return above the risk-free rate, divided by volatility. Use it for a whole
  portfolio.
- **Treynor ratio:** return above the risk-free rate, divided by beta. Use it for one part of a
  larger book.
- Two managers with the same return can have very different risk, so judge them by the ratio. See
  also [value at risk](value-at-risk.md#var-as-a-performance-measure).
