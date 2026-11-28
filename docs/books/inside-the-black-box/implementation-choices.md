# Implementation choices

[Inside the Black Box](index.md)

One idea can become many different strategies, depending on these choices:

- **Forecast target:** direction only, size of the move, duration, or confidence. A stronger signal
  usually justifies a bigger bet, but extreme signals are rare, so their reliability is the least
  proven ([portfolio construction](portfolio-construction.md)).
- **Time horizon:** from high frequency (within the day) through short term (a day to two weeks)
  and medium term to long term. Small differences matter far more at short horizons, because they
  are repeated over many trades. A 5/10-day and a 5/20-day moving-average system disagree much more
  than 150/300 and 60/100 do.
- **Bet structure:** a directional bet on one instrument, or a relative bet within pairs or larger
  groups. Pairs are easy to understand but hard to match well. Groups separate the common move from
  the stock's own move better. Groups can be defined statistically (adaptive but easily fooled) or
  by rules such as sectors (sensible but rigid). Relative bets are smoother in normal times and
  break when groupings fail.
- **Universe:** geography, asset class and instrument type. Quants prefer liquid instruments with
  good data and model-friendly behaviour, and they avoid names driven by events they can't model,
  such as biotech approvals.
- **Model definition and parameters:** the exact formula and lookbacks. Refitting adapts the model
  but risks [overfitting](overfitting.md).
- **[Conditioning variables](conditioning-variables.md).**
- **Run frequency:** running often trades on noise and pays more costs. Running rarely makes large,
  lumpy trades and depends on the moment you happen to look.

With only these few dimensions you already get dozens of versions of "value". The details are
where strategies differ, and often where any advantage comes from.

**Related:** [Conditioning variables](conditioning-variables.md) · [Overfitting and parsimony](overfitting.md) · [Alpha models: a short menu of ideas](alpha-models.md)
