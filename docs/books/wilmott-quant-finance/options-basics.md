# Options basics

[Index](index.md) · Chapters 1–3, 6–8 · Related: [implied volatility](implied-volatility.md),
[Jensen's inequality](jensens-inequality.md), [out of scope](out-of-scope.md)

We don't trade options. This page covers just enough to read option prices as
[market information](implied-volatility.md#reading-markets-with-implied-volatility).

## Products and no arbitrage (Ch. 1)
- Time value of money, then forwards and futures.
- First no-arbitrage argument: a forward price is pinned by the spot price plus the cost of
  carrying the position, whatever anyone thinks the price will do.

## Vocabulary and payoffs (Ch. 2)
- Calls, puts, strike, expiry, intrinsic and time value, payoff diagrams, writing options, margin.
- Options give gearing: a small stock move is a large percentage move in the option.
- **Put-call parity** links a call, a put, the stock and cash. When it seems to break, the cause is
  dividends, borrow costs or mispricing. A large gap can reveal an expensive borrow on a stock.
- Combinations express views on more than direction:
  - straddles and strangles on the *level* of volatility,
  - risk reversals on *skew*,
  - butterflies and condors on the *smile*,
  - calendar spreads on the *term structure*.

## Risk-neutral pricing (Ch. 3)
- A binomial tree shows you can price an option by hedging it with the stock, without knowing the
  real probability of an up or down move. The real drift drops out and only volatility remains.
- So the "risk-neutral" world is a pricing device, not a forecast. Option prices carry the
  market's view of **volatility**, not of direction.
- For speculation or risk work, simulations must use *real* drift, not risk-neutral drift (Ch. 22, 29).

## Black–Scholes (Ch. 6–7)
- Delta-hedging an option removes the stock risk. No arbitrage then gives the Black–Scholes partial
  differential equation. The one unobservable input is volatility.
- The assumptions behind it (constant volatility, continuous hedging, no costs, Normal returns) are
  all wrong in detail, and the model is still robust enough to be the market's common language.

## The greeks (Ch. 8)
| Greek | Sensitivity to | Notes |
|---|---|---|
| Delta | stock price | the hedge ratio |
| Gamma | delta's change | convexity; long options are long gamma |
| Theta | time | long gamma pays theta |
| Vega | volatility | |
| Rho | interest rates | |

**Implied volatility** is the volatility that makes the formula match the market price. Option
markets quote it instead of price. See [implied volatility](implied-volatility.md).
