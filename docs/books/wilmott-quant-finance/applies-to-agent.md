# What applies to `claude_trade`

[Index](index.md) · Next: [suggested changes](suggested-changes.md) · Overlaps:
[Paleologo notes](../elements-of-quantitative-investing/index.md)

The agent is a small, single-account paper day trader, flat every night. The stock book trades
opening-range breakouts and news, long and short, with 20% positions, fixed-percentage brackets, up
to 5 positions and gross exposure capped at 200%. The crypto sleeve is long-only, 24/7, capped at
10% of equity, with 2.5% / 5% brackets, a 24-hour time stop and news signals. The numbers below
are illustrations, using assumed volatilities rather than measured ones.

## Applies directly

### Brackets under a random walk
From [random walks](random-walks.md#the-square-root-of-time-rule) and
[Jensen's inequality](jensens-inequality.md): with no edge, what a bracket does depends only on the
stop and target distances measured in `sigma * sqrt(hold)`. Our brackets are fixed percentages, but
`sigma` varies several-fold between NVDA, a small-cap mover with 37× relative volume, and DOGE.

Under a driftless random walk:
- **Target before stop.** The chance of hitting the target `t` before the stop `s` is about
  `s / (s + t)`.
  - A 2% / 4% bracket gives 33%. With about 0.2% for costs and slippage, the break-even win rate is
    about 37%.
  - **So a win rate of 33–37% shows no edge.** The baseline to compare against is that, not 50%.
- **Expected time to exit.** It is about `s * t / sigma^2`. At a 4% daily volatility, a 2% / 4%
  bracket needs about half a trading day. Many ORB trades will end at the 3:48 PM flatten, and
  reviews should count those separately.
- **News path (1.5% / 3%, 45-minute time stop).** At a 4% daily volatility, sigma over 45 minutes
  is about 1.4%. With no drift, the chance of touching +3% within 45 minutes is about 3%, and of
  touching −1.5% about 27%. The target is only reachable if the news creates real drift. So the
  share of news trades that hit target directly measures whether Claude's news scoring works.
- **Crypto (2.5% / 5%, 24-hour time stop).** At BTC's roughly 3% daily volatility, the bracket
  needs about 1.4 days on average, which is longer than the time stop. With the 0.5% fee budget,
  the break-even win rate is about 40%, against a no-edge rate of 33%. Altcoins are more volatile,
  so the same percentages mean different things for each coin.

### A day's P/L is mostly noise
Drift grows with `t` and noise with `sqrt(t)`. Suppose a bracket trade wins 40% of the time. That
is a real edge of about 0.4% per trade, against a per-trade standard deviation of about 2.9%. To
show it at two standard errors takes about `(2 * 2.9 / 0.4)^2`, or about 216 trades.

The daily reviewer can change two parameters a day. The first review changed `min_price` based on
one trade and said so itself. Paleologo makes the same point; Wilmott supplies the reason.

### Volatility estimation
See [volatility estimation](volatility-estimation.md). Nothing in the agent estimates volatility
today. Yet the bars it already fetches carry open, high, low and close, which is enough for EWMA
or Garman–Klass. Fewer bars for the same accuracy matters early in the session, when the opening
range has only a few bars.

### Kelly and money management
From the [Kelly criterion](kelly-criterion.md), the blackjack analogy maps directly onto the agent:

| Blackjack | Agent |
|---|---|
| Counting cards | news and catalyst scoring |
| Playing strategy | ORB and bracket rules |
| Bet size | `position_pct` |

Two lessons follow.
1. **Sizing is very sensitive to the edge estimate.** For a 2% / 4% bracket, `f* = p/s - (1-p)/t`.
   That gives 0% of equity at a 33.3% win rate, 200% at 36% and 500% at 40%. A few points of win
   rate, well inside our measurement error, swing the "optimal" size from nothing to far past our
   hard limits. Kelly is a reason to stay small until the edge is measured, and afterwards a
   fraction of Kelly can serve as a ceiling.
2. **Bet more when the count is good.** Once calibrated, size should scale with signal quality
   instead of a flat 20%.

The hard limits in `agent/config.py` and `agent/crypto.py` stay as they are. Everything suggested
here works inside them.

### Correlation and crashes
From [crash risk](crash-risk.md) and [portfolio theory](portfolio-theory.md):
- **Five longs in a sell-off are close to one bet.** Shorts only offset them if their crash
  coefficients are similar.
- **Stops don't cap the loss in a gap or halt.** If all five positions stop out cleanly, the loss
  is 5 × 20% × 2% = 2% of equity, inside the 4% daily limit. But a stop is a barrier that gaps and
  trading halts jump past. News-driven small caps halt often and can reopen 10–20% away. The worst
  case comes from gaps, not from the stop distance.
- **The crypto sleeve is one bet.** Coins move with BTC, and altcoins typically have a `kappa`
  above 1.
- **The resting crypto stop can fail in a fast crash.** It is a stop-limit with its limit 1% under
  the stop, so a fast crash can gap through and leave it unfilled. The code-side stop every 5
  minutes is the backstop, and it market-sells into a thin book.

### Liquidity, leverage and controls
From [blow-ups](blow-ups.md):
- The design already covers the Barings lesson. Claude never places orders, the limits are in
  code, and the reviewer cannot edit them.
- Being flat every night and the cap on gross exposure cover part of the LTCM lesson.
- What remains is liquidity. On RETO, a 20%-of-equity order in a $5 stock filled 2% above the
  signal price.

### Options as information
From [implied volatility](implied-volatility.md#reading-markets-with-implied-volatility):
- **Implied move for catalyst names.** The at-the-money straddle shows the move the market has
  priced in. A stock that has already moved more is late to chase.
- **Implied vol for event-day sizing.** Shrink it toward realized vol before using it.
- **Fear gauges.** Steep put skew and the VIX level show demand for protection.
- **IBIT options for crypto.** Alpaca has no crypto options, but IBIT options are listed and their
  implied vol is a forward-looking proxy for BTC volatility.
- **Put-call parity gaps.** These hint at expensive borrow, which is squeeze risk before shorting a
  mover.

None of this means trading options.

## Applies in a reduced form
- **[Historical bootstrap](value-at-risk.md#simulation).** Resample our own journaled trades (and
  SPY days) to get daily P/L and drawdown distributions, fat tails included.
- **[Single-index thinking](portfolio-theory.md#capm-beta-and-index-models).** One index is enough:
  SPY for stocks, BTC for crypto. Use it to see how much of the book's risk is market risk.
- **[Cointegration](portfolio-theory.md#correlation-versus-cointegration).** A possible future
  market-neutral idea, for example a mover against its sector ETF. It doesn't fit an intraday ORB.
- **Monte Carlo of exit mixes.** Simulate under a random walk with real drift. This produces the
  baselines above.
- **[Volatility drag](random-walks.md#itos-lemma-and-volatility-drag).** Leverage on very volatile
  names costs growth even at zero edge.

## Does not apply
See [out of scope](out-of-scope.md).
- Black–Scholes as pricing machinery, the PDE methods, exotics and barriers.
- Interest-rate and credit models.
- Volatility arbitrage and delta-hedging P/L. Both need option positions.
- [Platinum hedging](crash-risk.md#platinum-hedging). We are flat overnight and can't trade options.
- Most chart patterns. Our ORB and VWAP rules are technical rules too, so Wilmott's skepticism
  applies. Their value has to come from the catalyst and volume filters, and it has to be measured.
