# Agent: research process (the biggest gap)

[Inside the Black Box](index.md) › [How the book applies to this agent](applies-to-agent.md)

**What the book says:** see [research method](research-method.md),
[testing metrics](testing-metrics.md), [overfitting](overfitting.md) and
[out-of-sample testing](out-of-sample.md).

**Findings:** the daily review loop goes against several of the book's rules.
- **Too few trades:** changing up to 2 parameters a day from 2 to 10 trades is fitting noise.
- **No out-of-sample discipline:** each change is judged on the next day's results, so every day
  [burns data](out-of-sample.md).
- **No parameter-sensitivity check:** we don't know whether `min_rvol` = 2.0 is on a plateau or a
  peak.
- **Daily rotation:** changing the model toward whatever just worked is trend following on the model
  itself, an extreme form of the [rotation](signal-blending.md) the book describes.

**Suggestions:**
1. **Change `REVIEW.md` so tuning needs evidence:** no parameter change until a path (orb, news,
   crypto breakout, crypto news) has at least 30 closed trades since that parameter last changed,
   except for bugs or safety. Keep reporting stats daily.
2. **A replay backtester** for the breakouts, using captured bars ([agent: data](agent-data.md)) and
   the live cost assumptions ([agent: costs](agent-costs.md)). Use it for parameter sweeps that look
   for plateaus, for resampled drawdowns, and to test new ideas before they trade.
3. **A holdout period:** keep the latest month out of every sweep and look at it once per proposed
   change, noting in the journal that it was looked at.
4. **Rolling stats per path in `journal/stats.json`:** hit rate, average win and loss, expectancy
   after costs, worst drawdown, and the score quantile study.
5. **Treat prompt changes like parameter changes:** record the prompt version in each news row and
   compare score quality before and after.

Back to [agent overview](applies-to-agent.md) · [suggested changes](suggested-changes.md)

**Related:** [Agent: alpha models](agent-alpha.md) · [Agent: data](agent-data.md) · [Agent: model risk and monitoring](agent-monitoring.md)
