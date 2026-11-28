# Agent: model risk and monitoring

[Inside the Black Box](index.md) › [How the book applies to this agent](applies-to-agent.md)

**What the book says:** see [quant risks](quant-risks.md), [monitoring](monitoring.md) and
[August 2007](august-2007.md).

**Findings:**
- **Implementation risk matters most at our size.** Several processes run independently: the cron
  tick, newswatch, the crypto tick, the flatten, and the review, which can edit code. The book's
  examples map onto ours:
  - a restart during market hours;
  - code edits by the review;
  - the safety net that closes any position not traded today;
  - races between the stock flatten and crypto.

  `order_lock` and the crypto stop reconciliation are good safeguards.
- **Regime change:** breakouts do well on trending days and bleed in chop. That is expected, not a
  bug, and it shouldn't be "fixed" by retuning.
- **Exogenous shocks:** the news filter and news exits are a systematic version of the book's
  override. `flatten` and `crypto_enabled: false` are the panic button.
- **Crowding:** top movers with breakouts is what many retail algorithms trade, so expect
  [adverse selection](adverse-selection.md) on the breakouts everyone sees.

**Suggestions:**
1. **A hit-rate and holding-time monitor:** alert when either moves more than 2 standard deviations
   from its long-run level over the last 20 trades.
2. **A regime tag per day** (trend or range day, from SPY) in `results.json`, with P/L by regime.
3. **Restart and stale-state tests:** no `watchlist.json`; a tick after the flatten time with open
   crypto; newswatch starting with an old sentiment file.

Back to [agent overview](applies-to-agent.md) · [suggested changes](suggested-changes.md)

**Related:** [Agent: research process (the biggest gap)](agent-research.md) · [Agent: execution](agent-execution.md)
