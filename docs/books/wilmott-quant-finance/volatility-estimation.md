# Volatility estimation

[Index](index.md) · Chapters 4, 9 · Related: [random walks](random-walks.md),
[implied volatility](implied-volatility.md), [suggested changes](suggested-changes.md#1-a-volatility-estimator-logged-at-every-entry)

Wilmott calls volatility "the most important and elusive quantity" in the theory: "we do not know
what volatility currently is, never mind what it may be in the future".

## Kinds of volatility
- **Actual:** the instantaneous amount of randomness. It is never observed directly.
- **Historical or realized:** measured over a stated past window, with a stated method.
- **Implied:** backed out of option prices. See [implied volatility](implied-volatility.md).
- **Forward:** volatility (actual or implied) over a future period.

## Moving window and the plateau
The simplest estimate is the standard deviation of the last N returns, all equally weighted. One
big return pushes the estimate up for exactly N days and then drops out all at once. Wilmott calls
that plateau "totally spurious".

## EWMA
`sigma_n^2 = lambda * sigma_{n-1}^2 + (1 - lambda) * R_n^2`, with `0 < lambda < 1`.
Recent returns weigh most, there is no plateau, and it only needs the last estimate and the latest
return.

## GARCH
GARCH mixes in a long-run mean variance, so forecasts revert to it over the horizon. Under EWMA,
the expected future variance stays at today's value instead.

## Range-based estimators
Range estimators use each bar's open, high, low and close, not just the close:
- **Parkinson** (high-low) is about 5 times as efficient as close-to-close.
- **Garman–Klass** (high-low-close) is about 7.4 times as efficient.
- Others adjust for drift.

Efficiency here means similar accuracy from far fewer bars. That matters because long windows
average over periods when volatility was different. The book's caveat is that at very short
timescales (minutes) returns are clearly not Normal.

## Fitting parameters
Maximum likelihood estimation is the general method: choose the parameters that make the observed
data most probable.

## Volatility models (overview)
| Model | Idea | Catch |
|---|---|---|
| Deterministic `sigma(S, t)` | calibrate to all option prices | unstable; recalibrating a week later never gives the same surface |
| Stochastic | volatility is itself random | what is the volatility of volatility? Hedging it needs another option |
| Jump diffusion | adds sudden jumps | can't be hedged fully |
| Uncertain | a range, with no probabilities | prices become non-linear |

## For the agent
The agent already fetches 5-minute stock bars and 15-minute crypto bars with open, high, low and
close. An EWMA or Garman–Klass estimate is cheap to add, and nothing estimates volatility today.
See [applies to the agent](applies-to-agent.md#volatility-estimation).
