# The black box: one system, separate jobs

[Inside the Black Box](index.md)

Narang splits every systematic strategy into the same parts:

| Module | Job | His metaphor |
|---|---|---|
| [Alpha model](alpha-models.md) | Forecast the instruments you trade | the optimist |
| [Risk model](risk-models.md) | Limit exposures you are not trying to be paid for | the pessimist |
| [Transaction cost model](transaction-costs.md) | Price the trades from current to target portfolio | the frugal accountant |
| [Portfolio construction](portfolio-construction.md) | Weigh the three inputs and pick the target portfolio | the arbiter |
| [Execution](execution.md) | Trade to the target as completely and cheaply as possible | |
| [Data](data.md) and [research](research-method.md) | Feed and build everything above | |

The alpha, risk and cost models feed portfolio construction. Portfolio construction produces a
target, and the difference between the target and current holdings is the list of trades
execution has to do.

Real systems merge or skip modules (a risk limit built into the alpha, no cost model at all), but
the jobs still exist. The useful audit question is "how does this system do each job, even
implicitly?" Many systems also feed their own fills back to improve the cost model.

**Related:** [What makes a strategy quant](what-is-a-quant.md) · [Alpha models: a short menu of ideas](alpha-models.md) · [Portfolio construction](portfolio-construction.md)
