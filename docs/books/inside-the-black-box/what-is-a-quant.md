# What makes a strategy quant

[Inside the Black Box](index.md)

A strategy is quant when both *what to hold* and *how much to hold* are decided systematically as
standard practice. If a human routinely makes either choice, it isn't. There is a spectrum in
between, such as screens that feed a human stock picker.

Humans still matter. They pick the idea, the universe, the speed and the design, and their good
or bad judgment is repeated on every trade the machine makes. They also keep a "panic button":
- removing a name the model can't understand (Narang's example is Merrill Lynch after the Bank of
  America deal, which a naive model would have shorted as "expensive");
- cutting overall leverage after an event the model can't price, such as 9/11.

The point is "garbage in, garbage out": a human steps in when the model is about to act on
information it can't see. See [exogenous shocks](quant-risks.md#exogenous-shocks).

**Related:** [The black box: one system, separate jobs](system-architecture.md) · [Risks particular to quant strategies](quant-risks.md) · [Judging an edge](edge.md)
