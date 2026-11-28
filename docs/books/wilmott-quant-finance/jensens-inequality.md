# Jensen's inequality

[Index](index.md) · Chapter 4 · Related: [random walks](random-walks.md),
[options basics](options-basics.md), [value at risk](value-at-risk.md#non-linear-positions)

## The idea
For a convex payoff `f` of a random price `S`:

`E[f(S)] >= f(E[S])`

**Example:** a stock at 100 will be at either 50 or 150 in a year, with equal chances. A call
struck at 100 pays nothing at the *expected* price, which is 100. But the *expected payoff* is
25: zero half the time and 50 the other half. So the order of averaging and applying the payoff
matters.

## How big the gap is
A Taylor expansion puts the gap at roughly `f''(E[S]) / 2` times the variance of `S`. That means
two things drive it:
- **convexity** of the payoff (gamma, for an option),
- **randomness** of the underlying (its variance).

## Why it matters
- Intuition built on linear positions (stocks, forwards) misleads on non-linear ones.
- Randomness itself has value for a convex payoff and is a cost for a concave one.
- Volatility drag (`mu - sigma^2/2`, see [random walks](random-walks.md#itos-lemma-and-volatility-drag))
  is the same effect applied to log wealth, which is concave.

## For the agent
A bracket order (stop plus target) and a time stop make the trade's payoff path-dependent and
non-linear. So the expected P/L can't be read off the expected price move. It depends on volatility
relative to the stop and target distances. See
[applies to the agent](applies-to-agent.md#brackets-under-a-random-walk).
