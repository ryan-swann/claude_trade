# Implied volatility

[Index](index.md) · Chapters 8–10 · Related: [options basics](options-basics.md),
[volatility estimation](volatility-estimation.md), [crash risk](crash-risk.md)

## Definition
Implied volatility is the volatility that makes the Black–Scholes price match the market price. It
is often read as the market's view of future volatility. Wilmott adds that it is "also influenced by
other effects such as supply and demand". Its one timescale is the option's expiry.

## Skews and smiles
If Black–Scholes were right, implied volatility would be flat across strikes. It isn't.
- **Skew:** implied vol slopes with strike. Equity markets show a negative skew. Out-of-the-money
  puts are dear because of demand ("fear"), and out-of-the-money calls are cheap because of supply
  ("greed").
- **Smile:** implied vol curves up at both ends.
- People overpay for protection because it costs pennies, even when it is dear in volatility terms.

## Is it a forecast?
Wilmott is skeptical: "I personally don't believe that the market is that statistically
sophisticated." Option prices reflect fear and greed as well as rational expectations.

## Implied versus realized
- In the book's data, the VIX (a 30-day implied vol on the S&P 500) averaged about 20%, while
  realized index volatility averaged about 15%. Implied usually sits above realized, because option
  buyers pay for insurance.
- Both are roughly lognormally distributed.
- If your forecast differs from the market's, you can try to profit by buying or selling options
  and delta-hedging. Which volatility you hedge with changes the risk of the profit, not its
  expected size. (That is volatility arbitrage, which is
  [out of scope](out-of-scope.md) for us.)

## How implied volatility moves
- **Sticky strike:** each strike keeps its own implied vol as the stock moves. This is common in
  equities.
- **Sticky delta:** implied vol follows moneyness. This is common in FX.
- The VIX has day-of-week and days-to-expiry patterns, partly because weekend news builds up.

## Reading markets with implied volatility
This part is our own synthesis from the book's tools, for a trader who doesn't trade options:
- **Expected move.** Implied vol gives the market's `sigma * sqrt(T)`. An at-the-money straddle
  expiring just after an event costs about `0.8 * S * IV * sqrt(T)`. That is the move the market
  has priced in.
- **Surprise or priced in?** Compare a stock's actual move with its implied move.
- **Fear gauge.** Steep put skew or a rising VIX shows demand for protection.
- **Borrow.** Put-call parity gaps hint at expensive borrow (see
  [options basics](options-basics.md#vocabulary-and-payoffs-ch-2)).
- **Forward-looking sigma.** On event days, historical volatility understates risk. Implied vol is
  a better input, but shrink it toward realized vol, since implied sits above realized on average.

See [applies to the agent](applies-to-agent.md#options-as-information) and
[suggested changes](suggested-changes.md#6-read-option-implied-information-read-only).
