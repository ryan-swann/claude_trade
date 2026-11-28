# Paul Wilmott Introduces Quantitative Finance (2nd ed., 2007)

These are notes on the book's first principles, in our own words. Each principle links to a short
page on one concept. The last two links say what applies to `claude_trade` and what we could change.
Nothing suggested here has been implemented. Quotes are short, and the book itself is not in the
repo.

The agent this is for is a small, single-account, paper day trader that is flat every night. It
runs a long/short stock book and a long-only crypto sleeve that uses news signals. Most of the book
(about 20 of 30 chapters) is about pricing and hedging derivatives, which we don't trade. What
carries over is how the book says prices move, how it measures volatility, how it sizes bets, how
it adds up risk, why firms blow up, and what option prices reveal to a stock trader.

Related notes: [Paleologo](../elements-of-quantitative-investing/index.md),
[Narang](../inside-the-black-box/index.md). Shelf: [docs/books](../README.md).

## First principles

1. **Model the randomness, not the forecast.** Treat prices as random and choose a good model for
   that randomness. Wilmott calls most technical analysis "bunk". See
   [random walks](random-walks.md) and [out of scope](out-of-scope.md#technical-analysis-appendix-b).
2. **Think in returns, not prices.** Once you work in returns, stocks, coins, FX and indices can all
   be modeled the same way. See [random walks](random-walks.md#returns-not-prices).
3. **Drift scales with time, noise with the square root of time.** Over short horizons the noise
   swamps any edge. This one fact drives most of what matters for a day trader. See
   [random walks](random-walks.md#the-square-root-of-time-rule) and
   [applies to the agent](applies-to-agent.md#a-days-pl-is-mostly-noise).
4. **Non-linear payoffs make randomness matter (Jensen's inequality).** The average of a convex
   payoff is larger than the payoff at the average. See [Jensen's inequality](jensens-inequality.md).
5. **Volatility is the key quantity, and nobody can observe it.** You can only estimate it, from the
   past or from option prices. See [volatility estimation](volatility-estimation.md) and
   [implied volatility](implied-volatility.md).
6. **Hedgers remove risk. Everyone else is placing a bet.** Derivatives pricing works because the
   risk is hedged away. Speculators need an edge, sizing and risk control. See
   [options basics](options-basics.md#risk-neutral-pricing-ch-3) and
   [Kelly criterion](kelly-criterion.md).
7. **An edge needs information, a strategy and money management.** That is Thorp's blackjack
   lesson. See [Kelly criterion](kelly-criterion.md#thorps-three-ingredients).
8. **Spreading money across positions helps until a crash.** In a crash, correlations go to one.
   See [portfolio theory](portfolio-theory.md), [value at risk](value-at-risk.md) and
   [crash risk](crash-risk.md).
9. **Real returns have fat tails, unlike the Normal curve.** The book says to "throw Normal
   distributions away" when you measure tail risk. See
   [value at risk](value-at-risk.md#tails-and-extreme-value-theory).
10. **Models are approximations.** Most disasters come from leverage, illiquidity, overconfidence
    and weak controls, not from bad maths. See [blow-ups](blow-ups.md).

## For `claude_trade`

- [Applies to the agent](applies-to-agent.md): what carries over, what applies in a reduced form,
  and what doesn't apply.
- [Suggested changes](suggested-changes.md): eight concrete changes, in a suggested order. None of
  them has been made.

## All pages

| Page | Book chapters |
|---|---|
| [Random walks](random-walks.md) | 4–5 |
| [Jensen's inequality](jensens-inequality.md) | 4 |
| [Options basics](options-basics.md) | 1–3, 6–8 |
| [Volatility estimation](volatility-estimation.md) | 4, 9 |
| [Implied volatility](implied-volatility.md) | 8–10 |
| [Kelly criterion](kelly-criterion.md) | 20 |
| [Portfolio theory](portfolio-theory.md) | 12, 21 |
| [Value at risk](value-at-risk.md) | 22 |
| [Crash risk](crash-risk.md) | 25 |
| [Blow-ups](blow-ups.md) | 26 |
| [Out of scope](out-of-scope.md) | 11–19, 23–24, 27–30, App. B |
| [Applies to the agent](applies-to-agent.md) | |
| [Suggested changes](suggested-changes.md) | |
