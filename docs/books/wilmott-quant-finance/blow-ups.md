# Blow-ups

[Index](index.md) · Chapter 26 · Related: [crash risk](crash-risk.md),
[value at risk](value-at-risk.md), [Kelly criterion](kelly-criterion.md#over-betting)

## The cases
| Case | What went wrong |
|---|---|
| Orange County | leveraged inverse floating-rate notes; the risk "should be obvious" |
| Procter & Gamble, Gibson Greetings | complex leveraged swaps the buyers didn't understand |
| Metallgesellschaft | hedged long-dated contracts with short-dated futures (basis risk), then hit cash-flow problems |
| Barings | one trader with no effective controls, and hidden losses |
| LTCM | huge leverage on many trades that were really one bet on calm markets |

## LTCM in more detail
- Capital of $4.8bn was levered into about $100bn of positions.
- The relative-value trades (European bonds, emerging-market debt against Treasuries, the German
  yield curve, swaption straddles) all assumed stability. Russia's default in August 1998 caused a
  flight to quality, and every one of them lost at the same time.
- Its VaR was rudimentary and it did little stress testing. It expected daily swings of about $45m,
  and lost $550m on one day.
- In the crisis it sold liquid assets and kept the illiquid ones.
- Copycat banks held the same trades, so there was no one to sell to.
- The lesson: "if you can't weather the storm in the short term your correct market view is
  irrelevant."

## Common themes
- overconfidence, and not understanding the risk;
- speculation at the wrong time or for the wrong reason;
- leverage ("overgearing");
- illiquidity and crowded trades;
- weak control over the people placing trades.

## Model humility
The chapter closes with Merton (1993): "The mathematics of the models are precise, but the models
are not", so apply them "only tentatively". Thorp turned down LTCM because, as he put it, nobody
there was "focusing clearly enough on the model".

## For the agent
See [applies to the agent](applies-to-agent.md#liquidity-leverage-and-controls).
