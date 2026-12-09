# Experiments

One running experiment per sleeve. The judging rule is fixed at the start and not extended.

| id | sleeve | change | hypothesis | start | how judged | status |
|---|---|---|---|---|---|---|
| S1 | stocks | `take_profit_pct` 0.04 -> 0.025 | The 4% target is rarely reached (2 of 14 trades; 7 ended at the flatten). A nearer target is hit more often without lowering the average return. | 2026-12-08 | First 12 closed non-lab ORB trades, or the close of 2026-12-29, whichever comes first. Keep if target exits are at least 25% of trades AND mean return per trade (price %, from fills) is at least 0.0%. Otherwise revert. Fewer than 6 trades by 12-29: revert. | running |
| C1 | crypto | `crypto_max_spread_pct` 0.003 -> 0.004 | Breakouts skipped at 0.30-0.40% spread (DOGE, XRP) are no worse than those we take, and add sample. | 2026-12-08 (live from this commit) | First 6 closed trades whose entry logged `spread_pct` above 0.003, or the close of 2026-12-28. Keep if their mean net return per trade is at least -0.64% (mean of the 12 closed trades before the start). Otherwise revert. None by 12-28: revert. | running |

## Baselines at the start
- Stocks, 11-27 to 12-07: 14 trades, 2 targets, 5 stops, 7 flattens. Mean return per trade -0.96% (+0.02% without ELRY).
  S1 uses the figure without ELRY, because the filter added on 12-07 would now block that entry.
- Crypto, 11-29 to 12-07: 12 closed trades, 5 wins, net -$188 after estimated fees, mean -0.64% per trade.

## Notes
- 2026-12-08: outside any experiment, `max_candidates` 40 -> 60 (live from 12-09). S1 trades from 12-09 on come from a
  wider candidate list. S1's judging rule is unchanged.
- 2026-12-09 progress: S1 9 of 12 trades (4 targets, mean +0.76%). C1 1 of 6 (mean -2.16%). No changes outside
  the experiments.
