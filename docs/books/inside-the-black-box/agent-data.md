# Agent: data

[Inside the Black Box](index.md) › [How the book applies to this agent](applies-to-agent.md)

**What the book says:** see [data](data.md) and [look-ahead bias](look-ahead-bias.md).

**Findings:**
- **IEX-only market data.** Bars, VWAP, rvol and quotes all come from IEX, a few percent of US
  volume. It is internally consistent (rvol compares IEX with IEX) but noisy for small caps, where
  the opening range and VWAP are built from a thin sample. The code already falls back to the last
  trade when there is no quote.
- **Unadjusted daily bars** (`adjustment: raw`) feed average daily volume, so after a split rvol is
  wrong for 20 days. The setting is in the `bars()` helper in `agent/alpaca.py`, which the review
  agent may not edit.
- **News timestamps:** the earlier fix uses the headline's own time, which is right. For any
  backtest, EDGAR acceptance times and Alpaca's `created_at` vs `updated_at` are the
  [look-ahead](look-ahead-bias.md) trap.
- **We capture our own data** in the journals and news logs, which is the book's best practice.

**Suggestions:**
1. **Split-adjusted daily bars for average volume.** This needs a human change: an optional
   `adjustment` argument on the `alpaca.py` data helper, leaving its paper guards and endpoints
   alone, plus a test.
2. **A spike filter** on the 5-minute bars used for the opening range: drop and journal a bar whose
   high or low is far from its neighbours.
3. **Snapshot decision data:** the quote at each decision and the forward 30-minute bars for every
   candidate, traded or not, into a daily file. The research suggestions depend on this.
4. **Compare IEX with consolidated volume** once a day, if the free data plan allows.

Back to [agent overview](applies-to-agent.md) · [suggested changes](suggested-changes.md)

**Related:** [Agent: research process (the biggest gap)](agent-research.md)
