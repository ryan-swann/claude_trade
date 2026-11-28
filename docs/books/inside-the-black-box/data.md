# Data

[Inside the Black Box](index.md)

**First principle:** the data decides what models you can build. Slow quarterly data can't drive a
model that trades in minutes, and bad data makes every test meaningless (the Mars Climate Orbiter
was lost to mixed-up units).

**Types:**
- *Price-related:* prices, volumes, trades and the order book. It updates fast and supports fast
  strategies.
- *Fundamental:* financial health, performance, worth and sentiment. Parsed news is a faster
  version of fundamental sentiment, not a new kind of data.

**Sources:** primary (exchanges, regulators, governments, companies, news agencies), secondary
vendors and tertiary aggregators. Each extra layer adds convenience but costs speed and control.
Mapping identifiers between vendors needs a "security master".

**Cleaning:**
- *Missing data:* treat "unknown" differently from zero; carry the last value forward, or
  interpolate in history.
- *Bad prints and unit errors:* spike filters, ideally ones that alert a human, because some
  spikes are real (Mexican peso and Bund flash moves); cross-check vendors.
- *Corporate actions:* an unadjusted 3:1 split looks like a 67% crash.
- *Wrong timestamps:* capture and timestamp your own data to check them.
- *[Look-ahead bias](look-ahead-bias.md).*

**Storage:** flat files (lean), relational databases (flexible but slower), or data cubes (one row
per instrument per date). Pick the one that fits the problem.

The best firms collect their own data from primary sources.

**For this agent:** see [agent: data](agent-data.md).

**Related:** [Look-ahead bias](look-ahead-bias.md) · [Research: the scientific method](research-method.md) · [Agent: data](agent-data.md)
