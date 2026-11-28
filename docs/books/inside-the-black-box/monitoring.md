# How quants monitor risk

[Inside the Black Box](index.md)

- **Exposure monitors:** group positions by sector, size, style, asset class and VaR, and check
  them against limits *and* against what you expect the model to hold. Unusual exposures are an
  early warning.
- **P&L monitors:** look at whether money is being made and also *how*: the intraday shape of the
  P&L (in 2007 it ticked lower with nearly every trade), realised vs unrealised gains, hit rate, and
  whether losers are being held longer or winners sold sooner than usual.
- **Execution monitors:** orders being worked, fill rates for limit orders, slippage and impact.
- **Systems monitors:** processing latency, order round-trip time and infrastructure health. These
  catch the most common errors, implementation bugs ([quant risks](quant-risks.md)).

Monitoring doesn't create an [edge](edge.md), but poor monitoring can throw one away. It is what
lets you tell turbulence from a model that is actually broken.

**For this agent:** see [agent: monitoring](agent-monitoring.md).

**Related:** [Risks particular to quant strategies](quant-risks.md) · [Judging an edge](edge.md) · [Agent: model risk and monitoring](agent-monitoring.md)
