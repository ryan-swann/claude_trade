# Data-driven (data-mining) alphas

[Inside the Black Box](index.md)

**Idea:** let algorithms find patterns without a theory. Find past conditions like today's, and
trade if the outcomes that followed were favourable.

**Advantages:** fewer competitors, and it can find effects nobody has named. It may suit very
short horizons, where theory is thin and data is plentiful.

**Problems:**
- Feed in irrelevant inputs (Narang's example is the phases of the moon) and you will find
  spurious relationships.
- The search can be enormous, and you still have to choose what "current", "condition" and
  "similar" mean, which is judgment.
- It assumes the future looks like the past, so it needs constant refitting, which carries its own
  [overfitting](overfitting.md) risk.
- Narang's verdict is that, in general, these strategies do not work, with a few exceptions.

**Where machine learning helps more:** setting parameters
([implementation choices](implementation-choices.md)) and blending signals
([signal blending](signal-blending.md)).

The trade-off between using recent data (more relevant) and long histories (more statistical
power) runs through all quant research. See [research method](research-method.md).

**Related:** [Overfitting and parsimony](overfitting.md) · [Blending alpha signals](signal-blending.md) · [Research: the scientific method](research-method.md)
