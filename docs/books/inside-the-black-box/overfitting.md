# Overfitting and parsimony

[Inside the Black Box](index.md)

**Definition:** asking too much of the data. The model explains the past closely but guides the
future poorly. Markets are extremely noisy, so a model that explains them closely deserves extreme
suspicion.

**Sources:**
- **Too many factors.**
- **Too many conditions:** "down 1 day, up 10, down 20, up 100" is fragile however good the story
  behind it.
- **Too few trades:** a rule with three signals in 40 years proves nothing however profitable it
  looks.
- **Tuned parameters:** choose a point on a broad **plateau** of good results, not a lonely
  **peak** surrounded by poor ones, and not the edge of a cliff.
- **Frequent refitting:** adds complexity, and is often done on too little data.

**Parsimony (Occam's razor):** use as few assumptions as possible. Simple models are easier to test
and more robust. Narang's guiding line is Einstein's: "as simple as possible, but not simpler".

**Setting parameters:**
- by prior conviction, with no fitting at all (it either works or doesn't);
- or by sweeping values and choosing a robust region.

**The trade-off:** general models are robust but rarely precise. Specific models can be precise
but break when conditions change.

**For this agent:** retuning daily from a handful of trades is the clearest case. See
[agent: research](agent-research.md).

**Related:** [Out-of-sample testing and burning data](out-of-sample.md) · [What makes a good model: testing metrics](testing-metrics.md) · [Agent: research process (the biggest gap)](agent-research.md)
