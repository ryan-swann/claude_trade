# How the book applies to this agent

[Inside the Black Box](index.md)

This repository's agent has two sleeves:
- **Stocks** (`agent/trader.py`, `strategy.py`, `newswatch.py`): an opening-range breakout plus a
  Claude news path, long and short, flat every night.
- **Crypto** (`agent/crypto.py`, `crypto_news.py`): a 24/7 long-only sleeve with news signals.

| Module | Stocks | Crypto | Detail |
|---|---|---|---|
| Alpha | Intraday **trend** (opening-range breakout, gated by VWAP side, rvol and Claude's bias); **news sentiment** via the fast path | **Trend** (6-hour breakout on volume above the 24-hour EMA); **news sentiment** with price confirmation | [agent: alpha](agent-alpha.md) |
| Risk | Hard caps: 20% per position, 5 positions, 200% gross, 4% daily loss stop, PDT floor, flat by 3:48 PM. No net-market, sector or correlation limits | 10% sleeve cap, 5% per coin, 2 coins, 1% daily loss stop, cooldown. Coins treated as independent | [agent: risk](agent-risk.md) |
| Costs | Implicit: spread cap, drift cap, limit cushion. No cost estimate per trade | Explicit: target at least 3x the round-trip taker fee; P/L logged net of fees | [agent: costs](agent-costs.md) |
| Portfolio | Equal dollars, first come first served across ticks, ranked by an ad hoc score | Equal dollars, first come first served | [agent: portfolio](agent-portfolio.md) |
| Execution | Marketable limit bracket from the live quote, canceled if unfilled after 3 min | Limit entry, market exits, resting GTC stop-limit as backstop | [agent: execution](agent-execution.md) |
| Data | IEX bars and quotes, unadjusted daily bars, Alpaca news, EDGAR 8-Ks | Alpaca crypto bars and quotes; coins tagged from headline text | [agent: data](agent-data.md) |
| Research | Daily Claude review tunes up to 2 parameters a day; no backtest of the live strategies | Same daily review | [agent: research](agent-research.md) |
| Monitoring | `status.json` heartbeat, journals, daily review | Same, plus stop reconciliation | [agent: monitoring](agent-monitoring.md) |

The code already follows the book's [split into modules](system-architecture.md), and several of
its lessons are in place: the crypto fee hurdle, brackets built from the live quote, the news-age
check, and the fallback when IEX has no quote. The gaps are in research discipline, the *types* of
risk being held, and measuring costs.

All suggestions are collected in [suggested changes](suggested-changes.md).

## What is our edge?

None is proven yet. Using the book's [three sources of edge](edge.md):
- **Process:** possible, if the [research loop](agent-research.md) is built. It isn't yet.
- **Lack of competition:** the most plausible. An LLM can read 8-Ks and small-cap news in context
  at minute speed, and few traders cover these that way. The score
  [quantile study](testing-metrics.md) and time-decay test are how to check it.
- **Structure:** none. We pay spreads and taker fees.

Until the news path shows scores that line up with returns after costs, treat the agent as a
research platform that trades on paper, not as a strategy with an edge.

**Related:** [Suggested changes, in priority order](suggested-changes.md) · [Judging an edge](edge.md) · [The black box: one system, separate jobs](system-architecture.md)
