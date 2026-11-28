# Backtesting hygiene

[← Book index](index.md) · Ch. 8

**In one line:** Never use information in a backtest that you could not have used live that day, and keep backtest and production on the same code and data.

## Key points
- **Data sourcing:** know each field's definition and units; check provenance, completeness, quality controls, vendor transformations, and whether data are point-in-time or restated.
- **Leakage:** survivorship bias (backtest only on names that survived); financial data dated by period rather than release; restated data; split-adjusted prices used as features (a low old price reveals future splits); informative missingness; off-by-one t vs t+1 errors.
- **Process:** have a theory before testing; keep everything reproducible; use the same setup in backtest and production; calibrate the cost model to live fills; include borrow costs; fix the backtesting protocol and dataset in advance and rerun everything if the protocol changes.
- **Cross-validation** leaks information in time series (folds use the future). **Walk-forward** mimics production and should always be part of validation, but it uses less data and neither method handles testing many strategies. See [data snooping and RAS](data-snooping-ras.md).

## For claude_trade
Our risks are news timestamps (when we could have acted, not the stated time), point-in-time mover lists, and `research/event_backtest.py` replays that don't share production entry code. See change 8 in [suggested changes](suggested-changes.md#8-data-and-backtest-hygiene).

## Related
[Data snooping and the Rademacher Anti-Serum](data-snooping-ras.md) · [Returns and microstructure](returns-and-microstructure.md) · [Transaction costs and market impact](transaction-costs-market-impact.md) · [Performance metrics](performance-metrics.md) · [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md)
