# Agent: alpha models

[Inside the Black Box](index.md) › [How the book applies to this agent](applies-to-agent.md)

**What the book says:** see [alpha models](alpha-models.md), [trend following](trend-following.md),
[conditioning variables](conditioning-variables.md) and [blending](signal-blending.md).

**Findings:**
- **Both sleeves run the same idea.** The breakouts and the "price confirms the news" gates are all
  short-horizon momentum. A choppy, range-bound day hurts every entry path at once, so the sleeves
  don't diversify each other much.
- **The news path is the most distinctive alpha,** because Claude is reading the news. Gating it on
  momentum (+0.3% and 3x volume) is a sensible [secondary conditioner](conditioning-variables.md).
  But nobody has checked whether a Claude 0.8 beats a 0.7.
- **The breakout score rewards extension.** `score = rvol × (1 + |move| × 10) × …` ranks the stocks
  that have moved most as best. That is the [adverse-selection](adverse-selection.md) trap. The
  11-27 NVDA short, entered already down 3.9% from the open, is one example, though one trade proves
  nothing.
- **Fixed-percentage stops and targets ignore volatility.** A 2% stop is noise for a stock with a
  6% daily range and a wide stop for a utility.

**Suggestions:**
1. **A quantile study of Claude's scores:** bucket every scored headline, traded or not, by score
   and measure the forward 5, 15 and 30-minute return in the bias direction. If returns don't rise
   with the score, the threshold is arbitrary. The headlines are already in `journal/*-news.jsonl`;
   forward prices need to be added.
2. **A time-decay test:** the same rows, with entry delayed 1, 2, 5 or 10 minutes after the headline.
   This shows how much the 30 to 95 second LLM delay costs and whether `news_max_age_min` = 10 is too
   loose.
3. **Volatility-unit stops and targets:** k × ATR or the opening-range width, clamped inside the
   existing `BOUNDS` percentages. Do the same for crypto using the 15-minute bar ATR.
4. **Cap the extension term** in the breakout score, so a fresh break beats a stretched one.
5. **Later, one uncorrelated idea** (for example fading VWAP extremes when there is no news), and
   only after testing.

Back to [agent overview](applies-to-agent.md) · [suggested changes](suggested-changes.md)

**Related:** [Agent: research process (the biggest gap)](agent-research.md) · [Agent: portfolio construction](agent-portfolio.md)
