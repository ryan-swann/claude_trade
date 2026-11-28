# Leverage, volatility targeting and Kelly

[Inside the Black Box](index.md)

**Common practice:** VaR-style models scale leverage inversely to measured volatility and
correlation to keep risk constant.

**Narang's critique:**
- Other assets don't promise constant volatility, so why should quants?
- If you can forecast volatility, there are better uses for that skill, such as options.
- These models take too little risk in normal times and too much in turbulent ones.
- In 2007, falling volatility had pushed leverage up by 1.5 to 2 times. When volatility and
  correlations jumped together, everyone was told to cut at once
  ([August 2007](august-2007.md)).
- VaR also assumes normal distributions and linear relationships. The S&P had moves of 4 standard
  deviations about 119 times more often than a normal distribution predicts.

**What he prefers:** vary risk with the strength and certainty of the edge. The Kelly criterion
formalises this: size bets by the odds and the payoff. Because strategy returns come in streaks,
not as independent bets, practitioners use a fraction such as half-Kelly.

**For this agent:** a fixed size per trade with fixed stops avoids the volatility-targeting trap.
See [agent: risk](agent-risk.md) and [agent: portfolio](agent-portfolio.md).

**Related:** [Risk models](risk-models.md) · [August 2007: crowding and the ATM effect](august-2007.md) · [Agent: risk](agent-risk.md)
