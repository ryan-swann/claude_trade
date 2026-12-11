# Experiments

One running experiment per sleeve. The judging rule is fixed at the start and not extended.

| id | sleeve | change | hypothesis | start | how judged | status |
|---|---|---|---|---|---|---|
| S1 | stocks | `take_profit_pct` 0.04 -> 0.025 | The 4% target is rarely reached (2 of 14 trades; 7 ended at the flatten). A nearer target is hit more often without lowering the average return. | 2026-12-08 | First 12 closed non-lab ORB trades, or the close of 2026-12-29, whichever comes first. Keep if target exits are at least 25% of trades AND mean return per trade (price %, from fills) is at least 0.0%. Otherwise revert. Fewer than 6 trades by 12-29: revert. | **kept** 12-10: 12 of 12 trades, 6 target exits (50%), mean +0.84% per trade |
| C1 | crypto | `crypto_max_spread_pct` 0.003 -> 0.004 | Breakouts skipped at 0.30-0.40% spread (DOGE, XRP) are no worse than those we take, and add sample. | 2026-12-08 (live from this commit) | First 6 closed trades whose entry logged `spread_pct` above 0.003, or the close of 2026-12-28. Keep if their mean net return per trade is at least -0.64% (mean of the 12 closed trades before the start). Otherwise revert. None by 12-28: revert. | running |
| S2 | stocks | `news_min_score` 0.7 -> 0.6 | Calls at 0.7+ in market hours are about one a day, and the news path has made 1 trade since 11-27, too few to judge it. Calls scored 0.60-0.69 are worth trading and add sample. | 2026-12-10 (live from 12-11) | Closed trades (news entries, or ORB entries given their bias by a news-fast call) whose call scored 0.60-0.69: the first 6, or the close of 2026-12-31. Keep if their mean return per trade (price %, from fills) is at least 0.0%. Otherwise revert. Fewer than 3 by 12-31: revert. | running |

## Baselines at the start
- Stocks, 11-27 to 12-07: 14 trades, 2 targets, 5 stops, 7 flattens. Mean return per trade -0.96% (+0.02% without ELRY).
  S1 uses the figure without ELRY, because the filter added on 12-07 would now block that entry.
- Crypto, 11-29 to 12-07: 12 closed trades, 5 wins, net -$188 after estimated fees, mean -0.64% per trade.

## Notes
- 2026-12-08: outside any experiment, `max_candidates` 40 -> 60 (live from 12-09). S1 trades from 12-09 on come from a
  wider candidate list. S1's judging rule is unchanged.
- 2026-12-09 progress: S1 9 of 12 trades (4 targets, mean +0.76%). C1 1 of 6 (mean -2.16%). No changes outside
  the experiments.
- 2026-12-10: S1 judged and kept (counted in order of exit; counting by entry gives the same result). S2 started.
  C1 2 of 6 (XRP -2.16%, DOGE -0.58%; mean -1.37%).
- 2026-12-11: S2 1 of 6 (MBX short, +0.15%). C1 stays at 2 of 6 (no qualifying entry). No changes outside the experiments.
