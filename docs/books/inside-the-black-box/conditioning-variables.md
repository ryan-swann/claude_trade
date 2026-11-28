# Conditioning variables

[Inside the Black Box](index.md)

Conditioning variables change when or how a signal is acted on.

**Modifying conditioners** change how a signal is used, based on its own behaviour:
- **Stop-loss:** follow the signal unless it has lost enough. Essential when there are many false
  signals and a few big winners, as in [trend following](trend-following.md).
- **Profit target:** take gains once a position has run far, on the view that it gets riskier the
  further it goes.
- **Time stop:** exit a position whose signal has gone stale.

**Secondary conditioners** need agreement between signals:
- "Growth at a reasonable price" needs both growth and cheapness.
- Buy dips only in an uptrend (reversion conditioned on trend).
- Trust a trend only on high volume ([technical sentiment](technical-sentiment.md)).

Rule-based pattern recognition is mostly built from conditioners. Each extra condition is another
"if", and many "ifs" make a model fragile ([overfitting](overfitting.md)).

**For this agent:** the stock bracket orders (stop and target), the 45-minute news time stop, and
the gates (VWAP side, rvol, Claude's bias agreeing, price confirming the news) are all conditioners.
See [agent: alpha](agent-alpha.md).

**Related:** [Blending alpha signals](signal-blending.md) · [Trend following (momentum)](trend-following.md) · [Overfitting and parsimony](overfitting.md) · [Agent: alpha models](agent-alpha.md)
