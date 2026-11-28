# What applies to claude_trade

[← Book index](index.md) · [Suggested changes](suggested-changes.md)

Which of the book's ideas fit `claude_trade`, which fit in a reduced form, and which don't.

Our situation in book terms: one account (~$100k paper), 5 stock positions at most, flat nightly,
holding periods of minutes to hours, signals from opening-range breakouts and Claude-scored news,
a daily Claude reviewer that tunes parameters, and a 10%-capped long-only crypto sleeve on 8
highly correlated coins with a 0.5% round-trip fee budget. One day of live history so far.

### Applies directly

| Idea | Why it fits us | Where it touches the code |
|---|---|---|
| [Sharpe standard error](performance-metrics.md) and [data-snooping haircuts](data-snooping-ras.md) | The reviewer tunes parameters daily on a handful of trades. That is the textbook setup for fitting noise. | `REVIEW.md`, `review-data` |
| [Volatility-based sizing](mean-variance-optimization.md) (equal risk per bet) | Every stock trade is 20% of equity with a fixed 2% stop, whether the name moves 1% a day or 15%. | `agent/risk.py` `size_entry`, `bracket_prices`; `agent/crypto.py` `size_crypto` |
| [EWMA / realized volatility](volatility-estimation.md) from 5-min bars | We already pull 5-min and 15-min bars; volatility is the one quantity we can estimate well. | `agent/strategy.py` `features`, `agent/crypto.py` `features` |
| [Square-root impact and spread costs](transaction-costs-market-impact.md) | The 11-27 RETO fill slipped 2% on a 20%-of-equity order in a thin name. Cost decides whether a 3-4% target is real. | `agent/trader.py` entry checks |
| [Correlated bets aren't diversification](mean-variance-optimization.md) | 5 longs in a risk-on tech morning, or 2 coins that are both BTC beta, are closer to one bet. | `size_entry`, `size_crypto` |
| [Beta-aware exposure (shrunk betas)](hedging.md) | Long/short book can carry large net market exposure by accident; crypto is almost entirely one factor. | new helper, journal fields |
| [Fractional Kelly with drawdown control](kelly-and-drawdown-control.md) | We have hard daily loss limits but no smooth reduction of risk after a losing stretch. | sizing multiplier |
| [Selection vs sizing attribution](performance-attribution.md), residual vs market P/L | Tells the reviewer whether a day was skill or market beta, and whether varying size helps. | `review-data`, `REVIEW.md` |
| [Backtest hygiene](backtesting-hygiene.md) (point-in-time news, leakage, survivorship, same code) | News timestamps, mover lists and `research/event_backtest.py` are all leakage risks. | `agent/newswatch.py`, `research/` |
| [Measure the IC of each signal](fundamental-law.md) | Every news call has a score and a direction; every ORB candidate has a score. That is a forecast we can correlate with what happened next. | journal, `review-data` |

### Applies in a reduced form

- **[Factor model](factor-models.md).** A full Barra-style or PCA model is overkill for 5 positions held for an hour.
  A two-factor version is enough: market (SPY, or QQQ for tech) and the stock's sector ETF, with
  betas from recent 5-min returns shrunk toward 1. For crypto, one factor (BTC) explains most of
  the variance; ETH/SOL/DOGE news calls only have alpha if the coin beats its BTC beta.
- **Signal aggregation** ([MVO](mean-variance-optimization.md)). The ORB score multiplies rvol, move size and a bias boost with arbitrary
  weights. The book's view is to convert each signal into a standardized expected return and add
  them. We can't fit that until we have IC estimates, so the first step is measurement.
- **[Hedging](hedging.md).** We could neutralize net beta with SPY, but with noisy intraday betas and a small
  book the shrinkage formula will often say "hedge only part, or not at all." Monitoring beta and
  capping it is the practical version.
- **[Capacity](performance-metrics.md).** Irrelevant in dollars at $100k, but the same logic applies per name: in low-priced
  movers our order can be a meaningful share of 5-min volume.

### Does not apply (or not yet)

- **Full [mean-variance optimization](mean-variance-optimization.md).** With 5 slots, binary signals and a few dozen trades, the
  estimation error in expected returns and correlations would swamp any gain. The book's own
  results (shrinkage toward equal risk, penalties, constraints as regularizers) point to simple
  equal-risk sizing as the right starting point at our scale.
- **[Fundamental factors](fundamental-factor-models.md)** (value, quality, size, etc.). They move over months; our holding period
  is minutes to hours.
- **Factor-mimicking portfolios, PCA turnover control, model linking, currency rebasing.** These
  are for books of thousands of names across regions.
- **Multi-period [impact-aware optimization](transaction-costs-market-impact.md).** We are flat every night and trade small relative to
  liquid names. A pre-trade cost check is enough.
- **Centralized vs decentralized aggregation.** Our stock and crypto sleeves are separate books;
  the book's result suggests that's fine as long as costs don't dominate.
- **Full [RAS](data-snooping-ras.md).** It needs a walk-forward return series for every variant tried. We can get most of
  the benefit from the Massart bound and from limiting how many variants we try.
- **Paper fills.** The book assumes real fills. Alpaca paper fills are optimistic (no queue, no real
  impact), so any edge measured on paper should be discounted for costs we don't observe.

Next: [suggested changes](suggested-changes.md).
