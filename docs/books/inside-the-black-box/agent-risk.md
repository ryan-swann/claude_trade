# Agent: risk

[Inside the Black Box](index.md) › [How the book applies to this agent](applies-to-agent.md)

**What the book says:** see [risk models](risk-models.md) and
[leverage and sizing](leverage-and-sizing.md).

**Findings:**
- **Unintended market exposure:** five longs on a strong open are effectively one bet on the market
  at up to 100% of equity, and the alpha doesn't forecast the market. Nothing limits net exposure.
- **Unintended theme exposure:** movers cluster by theme, for example several semiconductor stocks
  on an NVDA day. Different names, one driver.
- **Crypto is one factor:** the coins usually move together, so two coins is about one bet sized at
  10%. Crypto-linked stocks (COIN, MSTR, IBIT, miners) can also appear in the stock sleeve, stacking
  the same exposure.
- **Sizing is reasonable:** a fixed 20% per trade at a 2% stop risks about 0.4% of equity and avoids
  the [volatility-targeting](leverage-and-sizing.md) trap. Don't add account-level volatility
  targeting.

**Suggestions** (all inside the existing hard limits):
1. **A net exposure limit for stocks:** |longs − shorts| ≤ 60% of equity, or beta-weighted against
   SPY.
2. **A cluster cap:** at most 2 open positions in one sector, or with a 20-day correlation above
   0.7. Alpaca has no sector field, so this needs a small static map next to `universe.txt`.
3. **Treat crypto as one cluster:** a smaller second coin, or count crypto-linked stocks against the
   crypto sleeve's exposure.
4. **Report exposures in `status.json`:** net, beta-weighted and the largest sector.

Back to [agent overview](applies-to-agent.md) · [suggested changes](suggested-changes.md)

**Related:** [Agent: portfolio construction](agent-portfolio.md) · [Agent: model risk and monitoring](agent-monitoring.md)
