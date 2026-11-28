# Out-of-sample testing and burning data

[Inside the Black Box](index.md)

**Purpose:** check that a model whose parameters are fixed works on data it has never seen. A
useful check is out-of-sample R² compared with in-sample R²: about half or better is good.

**Variants:** one held-out block, a rolling window, or an expanding window.

**Traps:**
- **Going back and forth:** look at the out-of-sample result, fix the model, retest. The
  out-of-sample data has now become in-sample. Narang calls this "burning data".
- **Hindsight:** you already know what happened in the test period (the dot-com bubble burst), so
  you choose models that survive it.

**Defences:** keep strategy research and strategy selection separate; hide or randomise the
held-out data; or skip formal out-of-sample testing in favour of very few parameters set at
sensible values, judged with strict in-sample standards.

**For this agent:** a daily review that changes settings and is judged on the next day's results
burns every day. See [agent: research](agent-research.md).

**Related:** [Overfitting and parsimony](overfitting.md) · [Look-ahead bias](look-ahead-bias.md) · [Agent: research process (the biggest gap)](agent-research.md)
