# Testing assumptions: costs and shorts

[Inside the Black Box](index.md)

A backtest has no record of what trading would really have cost or allowed, so these are
assumptions:

- **Transaction costs:** assume zero costs and high-frequency strategies look wonderful. A 55% hit
  rate on a one-cent edge turns into a loss at one cent of cost per share. Underestimating costs
  makes you trade too much, overestimating makes you hold too long, and if you must err,
  overestimate ([transaction costs](transaction-costs.md)).
- **Short availability:** the best shorts are often on hard-to-borrow lists. A backtest that
  ignores this overstates what the short side adds, and historical borrow data is hard to get.

**For this agent:** the stock code already skips names that aren't easy to borrow. Any future
backtest needs the live cost assumptions. See [agent: research](agent-research.md).

**Related:** [Transaction cost models](transaction-costs.md) · [Research: the scientific method](research-method.md) · [Agent: research process (the biggest gap)](agent-research.md)
