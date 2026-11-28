# Suggested changes, in priority order

[Inside the Black Box](index.md) › [How the book applies to this agent](applies-to-agent.md)

None of these are made yet. Each would be its own small PR with tests. None touch the
`agent/alpaca.py` guards, the endpoints, `BOUNDS`, the hard limits in `agent/config.py`, or the
crypto hard limits.

| # | Change | Detail | Effort | Why |
|---|---|---|---|---|
| 1 | Log implementation shortfall for entries and exits in `review-data` | [costs](agent-costs.md) | S | Needed before costs or execution can be judged |
| 2 | Forward returns for every scored headline; score quantile study and time-decay table | [alpha](agent-alpha.md) | M | Tests whether the news edge exists |
| 3 | `REVIEW.md`: no parameter change before 30 trades per path; regime tag; rolling stats | [research](agent-research.md) | S | Stops fitting noise every day |
| 4 | Split-adjusted daily bars for average volume (human change to the `alpaca.py` data helper, not its guards) | [data](agent-data.md) | S | Removes a known source of bad rvol |
| 5 | Volatility-scaled stops and targets; size positions by risk | [alpha](agent-alpha.md), [portfolio](agent-portfolio.md) | M | Every trade risks the same amount |
| 6 | Net-exposure and sector caps; crypto counted as one cluster | [risk](agent-risk.md) | M | Removes unintended market and theme bets |
| 7 | Cost gate on stock entries (estimated cost ≤ target / 3) | [costs](agent-costs.md) | S | Same discipline as the crypto sleeve |
| 8 | Crypto take-profit as a resting maker limit | [costs](agent-costs.md) | S | About 0.10% saved per winning trade |
| 9 | Cap the extension term in the breakout score | [alpha](agent-alpha.md) | S | Avoids ranking the most stretched moves first |
| 10 | Replay backtester with parameter sweeps and a holdout period | [research](agent-research.md) | L | Basis for every later change |
| 11 | Restart and stale-state tests; halt-aware entries | [monitoring](agent-monitoring.md), [execution](agent-execution.md) | M | Cheap insurance against implementation errors |
| 12 | One uncorrelated alpha (for example a VWAP fade), only after it passes 10 | [alpha](agent-alpha.md) | L | Diversifies a book built on one idea |

Back to [agent overview](applies-to-agent.md)
