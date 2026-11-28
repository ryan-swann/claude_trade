# Random walks

[Index](index.md) · Chapters 4–5 · Related: [volatility estimation](volatility-estimation.md),
[Jensen's inequality](jensens-inequality.md), [applies to the agent](applies-to-agent.md)

## Returns, not prices
A $10 move means nothing until you divide it by the price. Wilmott models returns, so equities,
currencies, commodities and indices can all share one model. Interest rates are harder because
there is no such natural scale.

## What returns look like
Daily returns look like noise and are roughly Normal near the middle. In the book's example stock,
the mean daily return was about 0.3% and the standard deviation about 2.5%. That shape is typical:
the mean is tiny next to the spread.

## The square-root-of-time rule
Over a step of length `dt`:
- the expected return is `mu * dt` (the **drift**),
- the standard deviation is `sigma * sqrt(dt)` (the **volatility**).

These are the only scalings that make sense as the step shrinks. Two consequences follow:
- Over short horizons noise dominates. You may need months of data to see the drift at all, and the
  drift is "statistically very hard to measure".
- Over long horizons drift dominates. The expected path grows linearly in time, while the band of
  uncertainty grows like `sqrt(t)`.

## The standard model
In continuous time this becomes the lognormal random walk:

`dS = mu * S * dt + sigma * S * dX`

Here `dX` is a Wiener increment with mean 0 and variance `dt`. Wilmott calls this "the most widely
accepted model" for equities, currencies, commodities and indices. It can be simulated with one
line in a spreadsheet.

## Ito's lemma and volatility drag
Ito's lemma (Ch. 5) is the chain rule for random variables. It adds a second-order term that
ordinary calculus doesn't have. One result is that the median growth of a position is about
`mu - sigma^2 / 2`, not `mu`. Volatility costs compound growth even when the expected return is
unchanged. The same term reappears in the [Kelly criterion](kelly-criterion.md#the-growth-formula).

## Other random walks
Chapter 5 also introduces mean-reverting random walks, which pull back towards a long-run level.
They are used for interest rates and for volatility itself. See
[volatility estimation](volatility-estimation.md#garch).

## Limits of the model
Real returns have fatter tails than the Normal, especially over minutes. Volatility is not
constant. Prices can jump. See [value at risk](value-at-risk.md#tails-and-extreme-value-theory)
and [crash risk](crash-risk.md).

## For the agent
Stops, targets and time stops should be measured in units of `sigma * sqrt(holding time)`. See
[applies to the agent](applies-to-agent.md#brackets-under-a-random-walk).
