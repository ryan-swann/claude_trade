# Kelly criterion

[Index](index.md) · Chapter 20 · Related: [portfolio theory](portfolio-theory.md),
[random walks](random-walks.md#itos-lemma-and-volatility-drag),
[applies to the agent](applies-to-agent.md#kelly-and-money-management)

Wilmott: "the mathematics of gambling is almost identical to the mathematics of 'investing'". The
main difference is that a casino game's parameters are easier to measure.

## Thorp's three ingredients
Ed Thorp's blackjack system (*Beat the Dealer*, 1962) needs three things:
1. **Strategy.** Optimal play (when to hit, stand, split or double) cuts the house edge to about
   break-even.
2. **Information.** Counting cards tracks when the remaining deck favors the player. Blackjack has
   "memory"; roulette doesn't.
3. **Money management.** Bet big when the count is good, small otherwise, and size bets well.

## The growth formula
Bet a fixed fraction `f` of wealth on each of many independent bets, each with mean `mu` and
standard deviation `sigma` (with `mu` small). The expected long-run growth per bet is then about:

`g(f) = f * mu - f^2 * sigma^2 / 2`

It peaks at the **Kelly fraction** `f* = mu / sigma^2`.

For a two-outcome bet that wins `t` with probability `p` and loses `s` otherwise, the exact Kelly
fraction is `f* = p/s - (1 - p)/t`.

## Over-betting
- Betting more than Kelly raises volatility *and* lowers growth. At twice Kelly, growth is zero.
  Beyond that you shrink while still expecting to win each bet.
- Odds are never known exactly, so people use **half Kelly**. It gives half the volatility and
  about three-quarters of the growth, and stays well clear of over-betting.
- Many people find even full Kelly too aggressive because of the drawdowns. You can optimize other
  things instead, such as return per unit of risk (see
  [portfolio theory](portfolio-theory.md#performance-measures)).
- Frequency matters too. Total growth is about growth per bet times the number of bets, so a
  modest edge that comes up often can beat a big edge that comes up rarely. Wilmott points this out
  for signal-based traders.

## Bookmakers and real odds
- Bookmakers set odds from the money wagered, so the book balances. Real probabilities don't enter
  into it.
- Arbitrage across bookmakers is possible but rare. The sustainable edge is the gap between your
  estimate of the true probabilities and the odds offered.
- When you spread bets across horses, maximizing return divided by standard deviation is a natural
  middle ground. Maximizing expected return alone puts everything on one horse, and minimizing risk
  alone can lock in a certain loss.

## Thorp's roulette computer
Thorp and Shannon built a wearable computer to predict roulette, with a claimed 44% edge. The
lesson is that an edge comes from information others don't use.
