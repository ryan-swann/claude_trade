# Inside the Black Box: notes for this agent

Rishi K. Narang, *Inside the Black Box: A Simple Guide to Quantitative and High-Frequency
Trading*, 2nd edition (Wiley, 2013).

These are study notes in my own words, with only a few short quotes. They are not a substitute for
the book. The last part checks each idea against this repository: the stock day-trading agent
(opening-range breakout plus a Claude news path, long and short, flat every night) and the 24/7
long-only crypto sleeve with news signals. It suggests changes but does not make them.

---

## Part 1. The book's first principles

### 1. A quant system is a few separate jobs, fed by data and research

Narang breaks every systematic strategy into the same parts:

| Module | Job | His metaphor |
|---|---|---|
| Alpha model | Forecast what will happen to the instruments you trade | the optimist |
| Risk model | Limit exposures you are *not* trying to be paid for | the pessimist |
| Transaction cost model | Say what it costs to move from the current to the target portfolio | the frugal accountant |
| Portfolio construction | Weigh the three inputs above and pick the target portfolio | the arbiter |
| Execution | Trade from the current portfolio to the target as completely and cheaply as possible | |
| Data and research | Feed and build all of the above | |

Some systems merge or skip modules, but the jobs are always there, even when done implicitly. The
best way to understand (or audit) a system is to ask how it does each job.

### 2. What a quant is

A quant decides *what to hold* and *how much* systematically. Humans still design everything,
choose the universe, and keep a "panic button" to cut risk or remove names when the model can't see
something important, such as a merger announcement. Good judgment in design is multiplied by
every trade the machine makes, and so is bad judgment.

### 3. Alpha models: there are only a few real ideas

Narang defines alpha as skill in timing the selection and sizing of holdings, and argues
theory-driven quants mostly exploit six phenomena:

- **Price-based**
  - *Trend / momentum*: moves persist while a consensus slowly forms, or while people chase what
    is going up. Profits come from a minority of trades, so it lives or dies on cutting losers.
    The main danger is whipsaw.
  - *Mean reversion*: short-term supply and demand imbalances overshoot and snap back. You are
    paid to provide liquidity, and you risk standing in front of a real move ("picking up nickels
    in front of a steamroller"). Trend tends to work on longer horizons and reversion on shorter
    ones, so both can coexist.
  - *Technical sentiment*: volume, options activity, order-book shape. This has no clear economic
    story, and it is best used as a conditioning variable (for example, trust a trend only on high
    volume).
- **Fundamental**
  - *Value / yield*: being paid to hold something the market sees as risky, often against
    momentum.
  - *Growth / sentiment*: buying improving things. Analyst revisions and news sentiment belong here,
    as an earlier look at the same information.
  - *Quality*: leverage, stability, governance and fraud risk. This works best in stress.

Data-driven (data-mining) alphas skip the theory. They are rarer and harder, and the main risk is
finding patterns that are noise. Narang thinks they work mostly at very short horizons with
huge data sets, and that machine learning helps more with *setting parameters* and *blending
signals* than with finding alpha.

Two strategies built on the same idea can differ widely because of **implementation choices**:

- **Forecast target**: direction, size, duration or confidence. Bigger and more confident forecasts
  usually get bigger bets, but extreme signals are rare, so their reliability is the least proven.
- **Time horizon**: small changes matter much more at short horizons, because they are multiplied
  across many trades.
- **Bet structure**: a bet on one instrument, or a bet on one instrument against others (pairs or
  sectors). Relative bets are smoother in normal times but break when groupings change.
- **Universe**: liquid instruments give reliable costs, good data and more predictable behaviour.
  Quants avoid names that move on events they cannot model, such as biotech binary events.
- **Model definition and parameters**: the exact formula and lookbacks. Refitting often makes the
  model more adaptive and also more likely to overfit.
- **Conditioning variables**:
  - *Modifying conditioners* change how a signal is used. Stop-losses, profit targets and time
    stops are examples.
  - *Secondary conditioners* require two signals to agree, such as value plus momentum.
- **Run frequency**: running too often trades on noise and pays costs, and running too rarely makes
  big lumpy trades and misses prices.

**Blending alphas**: you can combine signals linearly (equal or regression weights), with
nonlinear rules (one signal switches another on, or weights depend on the regime), by rotating
weights toward whatever has worked recently, or with machine learning. Or you can build one
portfolio per signal and allocate between them. Almost any sensible mix beats a single signal
over time.

### 4. Risk models: be deliberate about exposures

Risk management is choosing and sizing exposures on purpose. It is not simply having less
risk. The distinction that matters: exposure to your alpha is the bet; any other exposure that
comes along with it (market direction, sector, size, a common macro driver) is **risk**, because
you are not forecasting it and should not expect to be paid for it.

- **Limit the amount**: hard caps (for example, 3% per position) or penalty functions that let a
  position grow past the limit only for a much stronger forecast. Measure risk by volatility, or by
  how similarly instruments move (dispersion and correlation).
- **Limit the type**: remove unintended exposures by hedging or by how the bet is built (long CVX and
  short XOM instead of only long CVX). Theory-driven risk factors (market, sector, size) are stable
  and easy to explain. Statistical ones (PCA) adapt but can be fooled, and they lag at regime
  changes.
- **Leverage**: Narang is sceptical of VaR-style volatility targeting. It adds leverage in calm
  markets and cuts it in a panic, and in 2007 that drove forced selling. He prefers to vary risk
  with the strength and certainty of the edge, in the spirit of Kelly, and he notes most
  practitioners use a fraction such as half-Kelly because returns come in streaks.

### 5. Transaction costs: a hurdle every trade has to clear

There are only two reasons to trade: the trade raises expected return, or it lowers risk, and in
either case by more than it costs. He reports that good quants lose 20 to 50% of gross returns to
costs.

- **Components**:
  - commissions and fees, which are fixed and easy to model;
  - **slippage**, the move between the decision and the order reaching the market, which is worst
    for momentum strategies and fast-moving names;
  - **market impact**, the price your own demand for liquidity pushes.
- **Model shapes**: flat, linear, piecewise-linear or quadratic in order size. A simple model is
  fine if your trade sizes barely vary. Refit the estimates from your own fills.
- **The asymmetry**: underestimating costs means you trade too much and bleed. Overestimating them
  means you hold too long. If you must err, overestimate.
- The cost model only *informs* the decision. Minimizing cost is the job of execution.

### 6. Portfolio construction: the arbiter

- **Rule-based approaches**:
  - **Equal weight** is a reasonable choice when you only trust the *direction* of a forecast. It
    also limits damage from bad data and from the "biggest signal is the most extended move"
    trap.
  - **Equal risk** weights inversely to volatility. Volatility is backward-looking, so it is
    fooled when calm names suddenly turn wild.
  - **Alpha-weighted** sizes by signal strength within caps. It makes the most of good signals,
    but momentum systems built this way tend to hold their largest positions right at reversals.
  - **Decision trees** apply a defined set of rules in order.
- **Optimizers** (mean-variance, Black-Litterman, factor-portfolio and resampled versions) need
  expected returns, volatilities and correlations. They are very sensitive to estimation error,
  and correlations are unstable. They suit relative-value books that already rely on stable
  relationships.
- **Intrinsic, single-instrument bets** fit rule-based sizing with risk caps and cost thresholds.
  A cost check can be folded straight into the signal: set the forecast to zero when expected
  return is below expected cost.

### 7. Execution

The goals are completeness (owning the portfolio you chose) and cheapness. The main levers are:

- **Aggressive vs passive**: market orders and orders that cross the spread are certain to fill
  but pay for it. Resting limit orders are cheaper and may earn rebates, but they may not fill,
  and they suffer **adverse selection**: they tend to fill exactly when the price is about to go
  against you. Momentum pairs with aggressive execution, mean reversion with passive. Stronger
  signals justify more urgency. A middle path is a limit order inside the spread.
- **Order size**: slice large orders, because impact grows faster than size.
- **Footprint**: predictable order patterns get exploited.
- **Measurement**: compare fills to the mid at the decision and to VWAP, and be aware that your
  own trades move the VWAP you are measured against.
- **Speed**: paying for low latency only makes sense if you trade often enough to recoup it.

### 8. Data

- What you can build depends on the data. Slow fundamentals can't drive a minutes-scale model.
- **Problems to expect**:
  - *Missing values*: treat "unknown" differently from zero.
  - *Bad prints and unit errors*: use spike filters, preferably ones that alert a human, because
    some spikes are real.
  - *Corporate actions*: unadjusted splits look like crashes.
  - *Wrong timestamps*.
  - **Look-ahead bias** from asynchronous data, such as quarterly numbers stamped with the quarter
    end but released weeks later, revised macro data, or closes at different times.
- The best firms capture and timestamp their own data in real time. Doing so is also the only way
  to check timestamps independently.

### 9. Research: the scientific method, with a fear of overfitting

- Observe, form a theory, deduce what must follow, then try to *falsify* it. Most ideas fail, and
  a good researcher accepts that.
- Markets change, so research never stops, and models decay.
- **What to look at in a test**:
  - the equity curve (lumpiness and idle stretches);
  - average return and variability;
  - worst drawdowns and recovery times, resampled because history is only one path;
  - predictive power: out-of-sample R² around 0.02 to 0.05 is excellent, and much higher usually
    means a bug;
  - **quantile studies**: forward returns should rise monotonically from the weakest to the
    strongest signal bucket;
  - hit rate, and Sharpe, Calmar and Omega ratios;
  - whether the strategy adds to what you already run;
  - **time decay**: returns when entry is delayed by one, two or more periods, to see how
    timing-sensitive and crowded it is;
  - **parameter sensitivity**: neighbouring parameter values should give similar results.
- **Overfitting** comes from too many factors, too many if-conditions, too few trades and tuned
  parameters. Choose parameters on a broad plateau, not a lonely peak. Prefer parsimony:
  "as simple as possible, but not simpler" (Einstein, quoted by Narang).
- **Out of sample**: every time you look at the out-of-sample data and go back to fix the model,
  you turn it into in-sample data ("burning data"). Hindsight about known periods is look-ahead
  too.
- **Test assumptions**: costs (a 55% hit rate on a one-cent edge loses money at a one-cent cost)
  and short availability (the best shorts are often hard to borrow).

### 10. Risks particular to quant strategies

- **Model risk**:
  - modelling something that shouldn't be modelled;
  - misspecification that only shows up in rare events;
  - **implementation errors**, the most common kind. Examples are Knight Capital's dormant code
    in 2012, and a firm whose execution server restarted before its alpha server, saw no signals,
    and liquidated 80% of the book.
- **Regime change**: relationships the model depends on break, often in several markets at once.
- **Exogenous shocks**: prices driven by information outside market data, such as wars,
  regulators or rumours.
- **Contagion / crowding**: other holders of the same trade are forced to sell. In August 2007,
  crowded quant books deleveraged together, losses were almost pure market impact, and prices
  recovered once the selling stopped.
- **Monitoring**:
  - exposures;
  - P&L, including *how* money is made: hit rate, and whether losers are held longer than usual;
  - execution: fill rates, slippage and impact;
  - systems health.

### 11. Judging an edge

An edge comes from the investment process (usually research and data skill), from a lack of
competition, or from market structure (such as rebates). Edges decay as competition arrives. How
a trader reacts to adversity matters: dropping a sound model after a little turbulence throws the
edge away, and so does holding a broken one too long. Good monitoring is what tells the two apart.

### 12. High-speed and high-frequency trading

Speed decides queue position for passive orders, how much you pay when crossing, and whether you
can cancel before being picked off. Firms that are not fast should not compete on the first
seconds after a public event. The useful lesson for slower traders: when slow and passive, expect
adverse selection; when slow and aggressive, expect slippage.

---

## Part 2. What applies to this agent

### Where the agent stands today

| Module | Stocks (`trader.py`, `strategy.py`, `newswatch.py`) | Crypto (`crypto.py`, `crypto_news.py`) |
|---|---|---|
| Alpha | Intraday **trend**: opening-range breakout, conditioned on VWAP side, relative volume and Claude's bias. **News sentiment** (growth/sentiment family) via the fast news path. | **Trend**: 6-hour breakout on volume above the 24-hour EMA. **News sentiment** from Claude with price confirmation. |
| Risk | Hard caps: 20% per position, 5 positions, 200% gross, 4% daily loss stop, PDT floor, flat by 3:48 PM. No net-market, sector or correlation limits. | 10% sleeve cap, 5% per coin, 2 coins, 1% daily loss stop, cooldown. Coins treated as independent. |
| T-cost | Implicit: spread cap, drift cap, limit cushion. No cost estimate per trade. | Explicit fee budget: target at least 3x the round-trip taker fee, P/L logged net of fees. |
| Portfolio | Equal-dollar positions, filled first come first served across ticks, ranked by an ad hoc score. | Equal dollars, first come first served. |
| Execution | Marketable limit bracket from the live quote, canceled if unfilled after 3 min. | Limit entry; exits are market orders; a resting GTC stop-limit as backstop. |
| Data | Alpaca IEX bars and quotes, raw (unadjusted) daily bars, Alpaca news, EDGAR 8-Ks. | Alpaca crypto bars and quotes; news tagged from headline text. |
| Research | Daily Claude review tunes up to 2 parameters a day from that day's trades. One event backtest script (`research/event_backtest.py`). No backtest of the live strategies. | Same daily review. |

The architecture already follows the book's split into modules, and several of its lessons are
already in the code: the crypto fee hurdle, the live-quote bracket that keeps the stop and target
in their intended shape, the news-age check, and the IEX-quote fallback. The gaps are mostly in
research discipline, risk *types*, and measuring costs.

### Alpha models

- **Both sleeves run the same idea.** The ORB, the crypto breakout and the "price confirms the
  news" gates are all short-horizon momentum. Narang's main point about blending is that one alpha
  family has long dry spells. A choppy, range-bound day hurts every entry path at once, so the
  sleeves are not diversifying each other much.
- **The news path is the most distinctive alpha**, because Claude is reading the news. It is
  conditioned on momentum (+0.3% and 3x volume), which is a reasonable secondary conditioner. The
  book warns that a theory-light signal needs evidence that its strength means something. Today
  nobody has checked whether a Claude 0.8 beats a 0.7.
- **The ORB score rewards extension.** `score = rvol × (1 + |move| × 10) × …` ranks the stocks that
  have already moved most as best. That is the adverse-selection trap the book describes for
  momentum, where the strongest signal comes at the end of the move. The 11-27 NVDA short (entered
  already down 3.9% from the open) is one example, though a single trade proves nothing.
- **Fixed-percentage stops and targets ignore volatility.** A 2% stop is noise for a stock with a
  6% daily range and a wide stop for a utility. In the book's terms, these modifying conditioners
  are not scaled to the instrument.

Suggestions:
1. **Calibrate Claude's scores with a quantile study.** Bucket every scored headline (traded or not)
   by score and measure the forward 5, 15 and 30-minute return in the bias direction. If returns
   don't rise from bucket to bucket, the score isn't telling us anything and the threshold is
   arbitrary. The data is already logged in `journal/*-news.jsonl`. This needs forward prices added
   to the review data.
2. **Run a time-decay test on the news path.** Using the same rows, measure the return when the
   entry is 1, 2, 5 or 10 minutes after the headline. This shows how much the 30 to 95 second LLM
   delay costs and whether `news_max_age_min` = 10 is too generous.
3. **Express stops and targets in volatility units.** For example, a stop at k × the 14-day ATR (or
   the opening-range width), clamped inside the existing `BOUNDS` percentages. Do the same for
   crypto using the 15-minute bar ATR.
4. **Stop rewarding extension in the ORB score.** Cap the `move` term, or rank by rvol and how
   close the price is to the breakout level, so a fresh break beats a stretched one.
5. **Later, add one uncorrelated idea** instead of tuning the same one: for example, an intraday
   mean-reversion signal (fading VWAP extremes without news) or a "no news, big move → fade"
   rule. Test it before trading it.

### Risk models

- **Unintended market exposure.** Five longs on a strong open are, in effect, one leveraged bet
  on the market at up to 100% of equity, and the alpha does not forecast the market. Nothing
  limits net exposure.
- **Unintended sector and theme exposure.** Movers lists cluster by theme (several semis on an
  NVDA day, several crypto miners on a BTC day). The book's oil example applies: different names,
  one driver.
- **Crypto is one factor.** BTC, ETH, SOL, AVAX, DOGE and LINK move together most of the time, so
  two coins is roughly one bet sized at 10%. Crypto-linked stocks (COIN, MSTR, IBIT, miners) can
  also appear in the stock sleeve, which stacks the same exposure across both sleeves.
- **Leverage sizing.** The current fixed 20% notional per trade is simple and avoids the
  VaR-targeting trap. Risk per trade is about 0.4% of equity at a 2% stop, which is reasonable.
  Don't add volatility targeting at the account level.

Suggestions (all inside the existing hard limits; none of them touch `BOUNDS` or the crypto hard
limits):
1. **Net exposure limit for stocks**, for example |longs − shorts| ≤ 60% of equity, or
   beta-weighted against SPY using a 60-day beta. A new long that would breach it is skipped, or
   needs a stronger score.
2. **A cluster cap.** No more than 2 open stock positions in the same GICS sector, or with a
   20-day return correlation above 0.7 with each other. Alpaca's asset data has no sector field, so this
   needs a small static sector map kept next to `universe.txt`.
3. **Treat crypto as one cluster.** If any coin is held, require a lower `crypto_position_pct` for
   the second coin, or count crypto-linked stocks (from the `crypto_news.py` proxy list) against
   the crypto sleeve's exposure when sizing stock entries.
4. **Exposure monitoring in `status.json`**: net exposure, beta-weighted exposure and the largest
   sector, so the review can see when the book was really one bet.

### Transaction cost models

- The stock side has no estimate of what a trade costs, so there is no check that a trade clears
  its cost. With a 4% target on liquid names this is fine. On fast news trades (3% target, 45
  minutes), and in small caps with wide or stale IEX quotes, slippage and the spread are a large
  share of the expected edge. The 11-27 RETO fill slipped 2% against a 4% target.
- The crypto side does what the book recommends: it puts the fee into the hurdle and reports P/L
  net of fees.
- Nothing measures realized costs per trade, so the cost model can't be learned from our own fills
  as the book advises.

Suggestions:
1. **Log implementation shortfall on every fill**: (fill − decision price) / decision price,
   signed so that positive is worse, split into the drift before the order (slippage) and the fill
   against the live quote (spread and impact). `enter()` already records `signal_price`, `ref` and
   `limit`. `review-data` only needs the fill to compute this. Do the same for exits, especially
   stop fills.
2. **A simple piecewise-linear cost model for stocks**: half the spread, plus a slippage term
   scaled by volatility, plus an impact term scaled by order size / average daily dollar volume.
   Fit it to (1) after about 50 fills. Until then, use a conservative flat estimate (0.15% per side
   for large caps, 0.5% for small caps).
3. **A cost gate**: skip a stock entry when estimated round-trip cost > target / 3, mirroring
   `MIN_TP_FEE_MULT` on the crypto side. Add this as a new tunable with its own bound. Don't change
   the existing ones.
4. **Crypto maker exits**: the target could rest as a GTC limit sell at the target price (maker fee
   0.15%) instead of a code-side market sell (taker 0.25%). That saves about 0.10% per winning round
   trip, about 20% of the 0.50% fee budget. Stops stay aggressive. The fee constants stay as they
   are; this only changes the order type.

### Portfolio construction

- Equal-dollar positions fit a direction-only forecast. The book's case for equal weighting
  (robust to bad data and to extended "strong" signals) supports leaving out alpha-weighted
  sizing.
- The real allocator is **first come, first served**: whichever signal fires on the earliest tick
  takes one of 5 slots and one of 12 entries, and better afternoon setups find no room. This is a
  decision tree nobody designed.
- An optimizer would be overkill and fragile for 5 intraday single-instrument bets.

Suggestions:
1. **Size by risk, not dollars**: qty = (risk budget per trade, for example 0.4% of equity) ÷ stop
   distance, still capped at `position_pct` and the gross limit. With volatility-based stops (Alpha
   3), every trade risks the same amount, which is the book's equal-risk weighting without its
   correlation estimates.
2. **Reserve capacity**: hold back a slot (or a share of `max_entries_per_day`) for the news path,
   or after 11:00, so the morning ORB rush can't take every slot.
3. Keep it rule-based. Revisit an optimizer only if the agent ever runs relative bets.

### Execution

- The stock side matches the book's guidance for momentum: marketable limits from the live quote,
  checks on drift and spread, cancellation when unfilled, and a smaller size when the price is
  worse. The cushion caps how much the order can cross.
- Speed: the news path takes about 20 s to poll, 30 to 95 s for the LLM, then waits for
  confirmation. The book's HFT chapters argue we should never compete for the first seconds after
  a headline. Our edge, if there is one, has to be in *interpretation* (which news matters, for
  which smaller names) and in the slower drift that follows. The confirmation rule fits this.
- Stops fill at market after the trigger. In a halt or a gap they can fill far beyond the stop.

Suggestions:
1. **Execution monitoring**: in the daily review, add fill rate for entries, average time to fill,
   share canceled as stale, and implementation shortfall by path (orb or news) and by price band.
   This shows whether `limit_cushion_pct` and `max_slippage_pct` are well set.
2. **Halt awareness**: skip entries in names that halted for LULD in the last 15 minutes, since a
   stop can't protect them. Alpaca's asset status or a large gap between consecutive bars can
   detect this.
3. Crypto maker exits, as in the cost section.

### Data

- **IEX-only market data.** Bars, VWAP, relative volume and quotes all come from IEX, a few percent
  of US volume. This is consistent (rvol compares IEX to IEX), but it is noisy for small caps:
  VWAP and the opening range are built from a thin sample, and quotes may be missing or stale (the
  code already falls back to the last trade). This is the book's "garbage in" warning at small
  scale.
- **Unadjusted daily bars** (`adjustment: raw`) for average daily volume. After a split, the
  20-day average volume is wrong for 20 days and rvol is distorted. This is the book's corporate
  actions point.
- **News timestamps**: the earlier fix uses the headline's own time, which is correct. EDGAR 8-K
  acceptance times and Alpaca `created_at` vs `updated_at` are the asynchronous-data trap to keep
  in mind for any backtest.
- **We already capture our own data**, through the journals and the news logs. That is the
  book's best practice, and it should be extended so research can replay a day.

Suggestions:
1. Use `adjustment: "split"` (or `all`) for the daily bars that feed average volume. The setting is
   hard-coded in the `bars()` helper in `agent/alpaca.py`, which the review agent must not edit, so
   this needs a human change: an optional `adjustment` argument on the helper, leaving the paper
   guards and endpoints alone. It also needs a test.
2. Add a simple spike/sanity filter on the 5-minute bars used for the opening range: drop a bar
   whose high or low is far from the bars around it, and journal it.
3. Snapshot the bars and quote at each decision (they are mostly logged in `features` already)
   and the forward 30-minute bars for every candidate, traded or not, into a daily file. This is
   the raw material for the research items below.
4. If the free data plan allows, compare IEX rvol with the screener's consolidated volume once a
   day to see how far they disagree.

### Research process (the biggest gap)

The daily review loop goes against several of the book's research rules:

- **Too few trades to learn from.** Tuning up to 2 parameters a day from 2 to 10 trades is fitting
  noise. The book's point about a strategy with three signals in 40 years applies on a smaller
  scale: a day's P/L says almost nothing about a parameter.
- **No out-of-sample discipline.** Each day's review looks at results, changes the model, and the
  next day's results are judged on the changed model. Every day is in-sample, and the history used
  to judge a change is the same history that suggested it. This is the book's "burning data".
- **No parameter-sensitivity check.** We don't know whether `min_rvol` = 2.0 sits on a plateau or a
  peak.
- **Daily rotation.** Narang describes rotating weights toward whatever worked recently as trend
  following on the model itself. A daily tuner is an extreme version of it.

Suggestions:
1. **Change `REVIEW.md` so tuning needs evidence**: no parameter change until a path (orb, news,
   crypto breakout, crypto news) has at least 30 closed trades since the last change to that
   parameter, unless there is a bug or a clear safety issue. The review still writes stats every
   day, but changes come in batches.
2. **Build a replay backtester** for the ORB and crypto breakout from the captured bars (Data 3) and
   Alpaca history. It should apply the live cost assumptions (Costs 2), since the 55%-hit-rate
   example shows costs decide the result. Use it to:
   - run parameter sweeps that look for plateaus (stop, target, `min_rvol`, `or_minutes`,
     `crypto_breakout_bars`);
   - resample trade sequences to get a range of drawdowns instead of a single figure;
   - test new ideas such as volatility stops and the fade signal before they trade.
3. **Hold out a period.** Keep the most recent month out of every sweep and look at it once per
   proposed change. Record in the journal that it was looked at.
4. **Track the metrics the book uses**, rolling per path: hit rate, average win / average loss,
   expectancy net of costs, worst drawdown, and the score quantile study (Alpha 1). Write them to
   `journal/stats.json` so the review compares like with like.
5. **Treat prompt changes like parameter changes.** Version `NEWS_PROMPT.md` and
   `CRYPTO_NEWS_PROMPT.md` in the logged news rows, and compare score quality before and after,
   rather than changing the prompt after a bad day.

### Risks and monitoring

- **Implementation risk** matters most at our size. There are several independent processes:
  cron tick, newswatch, crypto tick, flatten, and the review that edits code. The book's examples
  (code coming back to life, an execution server running without alpha signals) map onto ours:
  - a restart during market hours;
  - the review's code edits;
  - the "close overnight leftover" safety net that closes any position not traded today;
  - races between the stock flatten and crypto.

  `order_lock` and the crypto stop reconciliation are good. A few tests that simulate a restart
  and stale state would be cheap insurance.
- **Regime change**: ORB and breakouts do best on trending, high-volume days and bleed in chop.
  This is expected, not a bug. The review should label each day's regime (for example SPY range
  vs ATR, or VIX level) so a run of losses in chop isn't "fixed" by retuning.
- **Exogenous shocks**: the news filter and news exits are already a systematic version of the
  book's discretionary override. The manual `flatten` and `crypto_enabled: false` switches are
  the panic button. Keep them documented.
- **Crowding**: top movers with breakouts is what many retail algorithms trade. Expect adverse
  selection on breakouts that everyone sees. This is another reason to measure time decay and to
  prefer the news path's interpretive edge.

Suggestions:
1. Add a **hit-rate and holding-time monitor** to the review: alert when the win rate or the
   average loser's holding time over the last 20 trades moves more than 2 standard deviations from
   the long-run figure. The book's early warning was losers being held longer than usual.
2. Add a **regime tag** per day (trend day or range day, from SPY) to `results.json`, and report
   P/L by regime.
3. Add **restart and stale-state tests**: a tick with no `watchlist.json`, a tick after the flatten
   time with open crypto positions, and newswatch starting with an old sentiment file.

### What is our edge?

Honestly, none is proven yet. Using the book's three sources of edge:

- **Process**: possible, if the research loop above is built. It isn't yet.
- **Lack of competition**: the most plausible one. An LLM can read 8-Ks and small-cap news in
  context, and few human or systematic traders cover these at minute speed. The quantile and
  time-decay studies are how to test this.
- **Structure**: none. We pay spreads and taker fees.

Until the news path shows a monotonic score-to-return relationship that survives costs, the agent
should be treated as a research platform that happens to trade on paper, not as a strategy with an
edge.

---

## Part 3. Suggested changes, in priority order

None of these are made in this PR. Each would be its own small PR with tests. None touch
`agent/alpaca.py`, the endpoints, `BOUNDS`, the hard limits in `agent/config.py`, or the crypto
hard limits.

| # | Change | Module | Effort | Why first |
|---|---|---|---|---|
| 1 | Log implementation shortfall for entries and exits in `review-data` | T-cost / execution | S | Can't size a cost model or judge execution without it |
| 2 | Log forward returns for every scored headline; score quantile study and time-decay table in the review | Alpha / research | M | Tests whether the news edge exists at all |
| 3 | `REVIEW.md`: no parameter change before 30 trades per path since the last change; add a regime tag and rolling stats | Research | S | Stops fitting noise every day |
| 4 | Split-adjusted daily bars for average volume (human change to the `alpaca.py` data helper, not its guards) | Data | S | Removes a known source of bad rvol |
| 5 | Volatility-scaled stops and targets, and risk-based position sizing (clamped to existing bounds) | Alpha / portfolio | M | Every trade risks the same amount |
| 6 | Net-exposure and sector/cluster caps for stocks; crypto counted as one cluster | Risk | M | Removes unintended market and theme bets |
| 7 | Cost gate on stock entries (estimated round-trip cost ≤ target / 3) | T-cost | S | Same discipline the crypto sleeve has |
| 8 | Crypto take-profit as a resting maker limit | Execution | S | About 0.10% saved per winning trade |
| 9 | Cap the extension term in the ORB score | Alpha | S | Avoids ranking the most stretched moves first |
| 10 | Replay backtester with parameter sweeps and a holdout period | Research | L | Basis for every later change |
| 11 | Restart and stale-state tests; halt-aware entries | Model risk | M | Cheap insurance against implementation errors |
| 12 | One uncorrelated alpha (for example an intraday VWAP fade), only after it passes 10 | Alpha | L | Diversifies a single-idea book |
