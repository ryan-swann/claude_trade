# Trend following (momentum)

[Inside the Black Box](index.md)

**Idea:** once a significant move has started, it tends to continue.

**Why it might work:** a consensus forms slowly as new information arrives, so prices drift toward
a new equilibrium. There is also the "greater fools" story: people buy what is rising, which keeps
it rising.

**How it's defined:** total return over a lookback, moving-average crossovers (for example 60 vs
200 days), or breakouts from a recent range. Traders "filter" for a significant move because the
main enemy is **whipsaw**, a market that reverses about as often as the lookback.

**What to expect:**
- Wins on a minority of trades, often under 40%, and makes up for it with big winners and
  [stop-losses](conditioning-variables.md).
- Streaky returns. Narang says successful trend followers usually earn less than one point of
  return per point of downside.
- Suffers the most [slippage](transaction-costs.md#slippage), because it buys what is already
  moving, so it pairs with [aggressive execution](execution.md).
- If sized by signal strength, the largest position tends to be in place just as the trend
  reverses ([portfolio construction](portfolio-construction.md)).

Trend usually works on longer horizons than [mean reversion](mean-reversion.md), so the two can
coexist.

**For this agent:** the stock opening-range breakout and the crypto 6-hour breakout are both
intraday trend models. See [agent: alpha](agent-alpha.md).

**Related:** [Mean reversion](mean-reversion.md) · [Conditioning variables](conditioning-variables.md) · [Agent: alpha models](agent-alpha.md)
