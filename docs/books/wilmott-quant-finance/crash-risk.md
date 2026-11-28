# Crash risk (CrashMetrics)

[Index](index.md) · Chapter 25 · Related: [value at risk](value-at-risk.md),
[portfolio theory](portfolio-theory.md), [blow-ups](blow-ups.md),
[suggested changes](suggested-changes.md#5-a-pre-entry-crash-test-for-the-whole-book)

## Why crashes need their own method
- [VaR](value-at-risk.md) describes normal markets. A crash is a sudden fall, too fast to sell into
  ("fire sale" conditions).
- A crash is not just higher volatility. **All assets fall together**, so correlation goes to about
  one and diversification disappears when it is needed most.
- Wilmott prefers worst-case analysis to assumptions about how likely a crash is.

## The worst-case method
- Assume a market move of bounded size (for example −X% to +Y%) that cannot be traded or hedged
  through, and limit how many such moves happen. Assume nothing about their probability.
- Value the portfolio across that range and take the **worst** outcome. With a delta-gamma
  approximation there is a closed form. With full revaluation, search the range.
- No volatilities or correlations are needed. Those are the inputs that are least reliable in a
  crash anyway.

## Crash coefficients
- To handle many stocks, relate each to an index during extreme moves. If the index moves x%, stock
  i moves `kappa_i * x%`.
- Fit `kappa` with a zero-intercept line through the stock's returns on the 20–40 largest index
  days.
- `kappa` is not beta. Early results in the book suggest it is more stable than beta. On extreme
  days stocks track the index far more closely than on normal days.
- Three regimes ("rings of Saturn"): quiet days; stock-specific events while the market ignores
  them; and market-wide crashes or rallies where everything moves at once.

## Platinum hedging
Buying options trades a certain small cost (the bid-offer spread) for a smaller worst-case loss.
That is insurance, chosen optimally. We can't use it, since the agent doesn't trade options; see
[out of scope](out-of-scope.md).

## Margin and cash
What usually breaks firms is not the paper loss but a sudden need for cash to meet margin calls.
"Margin hedging" means arranging positions so that margin calls offset each other.
