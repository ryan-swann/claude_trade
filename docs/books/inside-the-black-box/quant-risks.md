# Risks particular to quant strategies

[Inside the Black Box](index.md)

### Model risk
- **Inapplicability:** modelling something that can't be modelled, or using a valid tool in the
  wrong place. VaR assumes normal distributions and linear correlations; mortgage models assumed
  defaults wouldn't happen together.
- **Misspecification:** fine most of the time, wrong in rare events. In 2007, quants modelled the
  liquidity of their own holdings but not everyone else's.
- **Implementation errors:** the most common kind. Examples:
  - a sign error that buys at the offer and sells at the bid;
  - Knight Capital's dormant code ($400M+ in 30 minutes, 2012);
  - AXA Rosenberg's hidden risk-model bug;
  - a firm whose execution server restarted before its alpha server, saw no signals, and sold 80%
    of the book.

### Regime change
Relationships the model relies on break, often in several markets at once. Schwab and Merrill
decoupled twice in a decade. Reversals in value vs growth ran 5 to 8 times faster than the trends
before them.

### Exogenous shocks
Prices driven by information outside market data: 9/11, the Iraq invasion, the Bear Stearns rescue,
the SEC short-sale ban. Mostly only a discretionary override helps
([what is a quant](what-is-a-quant.md)).

### Contagion / crowding
Other holders of the same trade are forced to sell. See [August 2007](august-2007.md).

**Defences:** [monitoring](monitoring.md). For this agent, see
[agent: monitoring](agent-monitoring.md).

**Related:** [August 2007: crowding and the ATM effect](august-2007.md) · [How quants monitor risk](monitoring.md) · [Agent: model risk and monitoring](agent-monitoring.md)
