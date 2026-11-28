# Inside the Black Box (Narang): first principles

Rishi K. Narang, *Inside the Black Box: A Simple Guide to Quantitative and High-Frequency
Trading*, 2nd edition (Wiley, 2013). Study notes in our own words with only short quotes, written
for the paper trading agent in this repository. Each linked page covers one concept. Start here and
follow the links to go deeper.

[All books](../README.md)

## The principles

1. **A trading system is a few separate jobs.** Alpha, risk, transaction costs, portfolio
   construction and execution, all fed by data and research. Audit a system by asking how it does
   each one. → [System architecture](system-architecture.md) ·
   [What makes a strategy quant](what-is-a-quant.md)
2. **There are only a few real alpha ideas.** On prices: [trend](trend-following.md),
   [mean reversion](mean-reversion.md) and [technical sentiment](technical-sentiment.md). On
   fundamentals: [value, growth and quality](fundamental-alphas.md). Strategies differ mainly in
   [implementation choices](implementation-choices.md) and
   [conditioning variables](conditioning-variables.md), and they get stronger when different ideas
   are [blended](signal-blending.md). Mining data without a theory rarely works
   ([data-driven alphas](data-driven-alphas.md)). → [Alpha models](alpha-models.md)
3. **Only take the risks you are paid for.** Exposure to your forecast is the bet; anything else
   that comes with it is risk to cap or hedge. Be wary of volatility-targeted leverage, and size by
   edge, using a fraction of Kelly. → [Risk models](risk-models.md) ·
   [Leverage and sizing](leverage-and-sizing.md)
4. **Every trade must beat its cost.** Commissions, slippage and impact eat 20 to 50% of quant
   returns. If you must guess, overestimate them. → [Transaction costs](transaction-costs.md)
5. **Portfolio construction is the arbiter.** For direction-only, independent bets, equal or
   risk-based weights within caps beat optimizers, which are sensitive to estimation errors. →
   [Portfolio construction](portfolio-construction.md) · [Optimizers](optimizers.md)
6. **Execution should match the alpha.** Momentum executes aggressively and pays slippage. Passive
   orders save money but suffer adverse selection. Don't compete on speed you don't have. →
   [Execution](execution.md) · [Adverse selection](adverse-selection.md) ·
   [High-speed trading](high-speed-trading.md)
7. **Data decides what you can build.** Clean missing values, bad prints, corporate actions and
   timestamps, and never let a test know something before it was public. → [Data](data.md) ·
   [Look-ahead bias](look-ahead-bias.md)
8. **Research is the scientific method plus a fear of overfitting.** Try to falsify ideas; judge them
   on drawdowns, monotonic quantile studies, time decay and parameter plateaus; keep models simple;
   don't burn the out-of-sample data. → [Research method](research-method.md) ·
   [Testing metrics](testing-metrics.md) · [Overfitting](overfitting.md) ·
   [Out-of-sample testing](out-of-sample.md) · [Testing assumptions](testing-assumptions.md)
9. **Quant strategies have their own failure modes:** model and implementation errors, regime
   change, outside shocks and crowding. Monitoring tells turbulence from a broken model. →
   [Quant risks](quant-risks.md) · [August 2007](august-2007.md) · [Monitoring](monitoring.md)
10. **An edge comes from process, from a lack of competition, or from market structure, and it
    decays.** → [Judging an edge](edge.md)

## For this agent

- [How the book applies to this agent](applies-to-agent.md): a module-by-module comparison and
  "what is our edge?"
  - [Alpha](agent-alpha.md) · [Risk](agent-risk.md) · [Costs](agent-costs.md) ·
    [Portfolio](agent-portfolio.md) · [Execution](agent-execution.md) · [Data](agent-data.md) ·
    [Research](agent-research.md) · [Monitoring](agent-monitoring.md)
- [Suggested changes, in priority order](suggested-changes.md)

## All pages

- [The black box: one system, separate jobs](system-architecture.md)
- [What makes a strategy quant](what-is-a-quant.md)
- [Alpha models: a short menu of ideas](alpha-models.md)
- [Trend following (momentum)](trend-following.md)
- [Mean reversion](mean-reversion.md)
- [Technical sentiment](technical-sentiment.md)
- [Fundamental alphas: value, growth, quality](fundamental-alphas.md)
- [Data-driven (data-mining) alphas](data-driven-alphas.md)
- [Implementation choices](implementation-choices.md)
- [Conditioning variables](conditioning-variables.md)
- [Blending alpha signals](signal-blending.md)
- [Risk models](risk-models.md)
- [Leverage, volatility targeting and Kelly](leverage-and-sizing.md)
- [Transaction cost models](transaction-costs.md)
- [Portfolio construction](portfolio-construction.md)
- [Portfolio optimizers](optimizers.md)
- [Execution](execution.md)
- [Adverse selection](adverse-selection.md)
- [Data](data.md)
- [Look-ahead bias](look-ahead-bias.md)
- [Research: the scientific method](research-method.md)
- [What makes a good model: testing metrics](testing-metrics.md)
- [Overfitting and parsimony](overfitting.md)
- [Out-of-sample testing and burning data](out-of-sample.md)
- [Testing assumptions: costs and shorts](testing-assumptions.md)
- [Risks particular to quant strategies](quant-risks.md)
- [August 2007: crowding and the ATM effect](august-2007.md)
- [How quants monitor risk](monitoring.md)
- [Judging an edge](edge.md)
- [High-speed and high-frequency trading](high-speed-trading.md)
- [How the book applies to this agent](applies-to-agent.md)
- [Agent: alpha models](agent-alpha.md)
- [Agent: risk](agent-risk.md)
- [Agent: transaction costs](agent-costs.md)
- [Agent: portfolio construction](agent-portfolio.md)
- [Agent: execution](agent-execution.md)
- [Agent: data](agent-data.md)
- [Agent: research process (the biggest gap)](agent-research.md)
- [Agent: model risk and monitoring](agent-monitoring.md)
- [Suggested changes, in priority order](suggested-changes.md)
