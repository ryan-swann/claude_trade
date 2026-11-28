# The Elements of Quantitative Investing (G. Paleologo, 2025)

First-principles summary of the book, written in our own words. Each principle links to a
short concept page; each concept page links back here and to its neighbours, so you can start
broad and drill into one idea at a time. Quotes are kept short and the book itself is not in the
repo.

**For the agent:** [What applies to claude_trade](applies-to-claude-trade.md) ·
[Suggested changes](suggested-changes.md)

## The book in one paragraph

The book is written for quant researchers and PMs running thousands of names at hedge funds.
Most of its machinery (factor models, optimizers, multi-period execution) is built for that
scale. What carries over to a small day trader is its habit of treating every estimate as
uncertain, plus a handful of directly usable results: volatility-based sizing, honest Sharpe
statistics, data-snooping haircuts, cost-aware entry, shrunk hedges, drawdown-controlled Kelly
sizing, and selection-versus-sizing attribution.

## First principles

1. **Theory is cheap; pick the simplest tool that answers a real question.** Almost everything
   in the book is linear or quadratic. If an idea fails in a toy model it won't work in a complex
   one. See [mean-variance optimization](mean-variance-optimization.md) and
   [factor models](factor-models.md) for how far simple tools go.
2. **Use legible methods.** Prefer established math whose behaviour you can inspect, explain
   and critique. See [evaluating risk models](evaluating-risk-models.md).
3. **Model the error from the start.** Every estimate has an error bar, and the error changes the
   right decision. See [estimation error and regularization](estimation-error-and-regularization.md),
   [performance metrics](performance-metrics.md), [hedging](hedging.md) and
   [Kelly sizing](kelly-and-drawdown-control.md).
4. **Justify heuristics from first principles.** Exponential weighting, shrinkage, myopic
   optimization and stop-losses all fall out of simple models. See
   [volatility estimation](volatility-estimation.md) and
   [Kelly and drawdown control](kelly-and-drawdown-control.md).
5. **Know where your edge comes from.** Risk premia, liquidity provision, others' funding limits,
   predictable flows, or better information. See [sources of excess returns](sources-of-excess-returns.md)
   and [the investment process](investment-process.md).
6. **Risk means volatility, measured honestly.** Fat tails still leave variance estimable, and
   volatility is the shared language of risk and alpha. See
   [returns and microstructure](returns-and-microstructure.md) and
   [volatility estimation](volatility-estimation.md).
7. **Backtest and production must be the same process.** Same point-in-time data, same code,
   same costs, and a haircut for every variant you tried. See
   [backtesting hygiene](backtesting-hygiene.md) and [data snooping and RAS](data-snooping-ras.md).
8. **Performance = skill x breadth − costs, sized for survival.** See
   [the fundamental law](fundamental-law.md), [alpha spanned vs orthogonal](alpha-spanned-vs-orthogonal.md),
   [transaction costs](transaction-costs-market-impact.md),
   [Kelly sizing](kelly-and-drawdown-control.md) and
   [performance attribution](performance-attribution.md).

## All concept pages

| Area | Pages |
|---|---|
| Landscape (Ch. 1) | [Sources of excess returns](sources-of-excess-returns.md) · [The investment process](investment-process.md) |
| Returns and risk (Ch. 2-3) | [Returns and microstructure](returns-and-microstructure.md) · [Volatility estimation](volatility-estimation.md) · [Performance metrics](performance-metrics.md) |
| Factor models (Ch. 4-7) | [Factor models](factor-models.md) · [Alpha spanned vs orthogonal](alpha-spanned-vs-orthogonal.md) · [Fundamental factor models](fundamental-factor-models.md) · [Statistical factor models](statistical-factor-models.md) · [Evaluating risk models](evaluating-risk-models.md) |
| Backtesting (Ch. 8) | [Backtesting hygiene](backtesting-hygiene.md) · [Data snooping and RAS](data-snooping-ras.md) |
| Portfolio construction (Ch. 9-10) | [Mean-variance optimization](mean-variance-optimization.md) · [The fundamental law](fundamental-law.md) · [Estimation error and regularization](estimation-error-and-regularization.md) |
| Trading and hedging (Ch. 11-12) | [Transaction costs and market impact](transaction-costs-market-impact.md) · [Hedging](hedging.md) |
| Over time and after the fact (Ch. 13-14) | [Kelly and drawdown control](kelly-and-drawdown-control.md) · [Performance attribution](performance-attribution.md) |
| For the agent | [Applies to claude_trade](applies-to-claude-trade.md) · [Suggested changes](suggested-changes.md) |

[All books](../README.md)
