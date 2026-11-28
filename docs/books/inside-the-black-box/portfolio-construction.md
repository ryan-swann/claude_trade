# Portfolio construction

[Inside the Black Box](index.md)

The arbiter between the [alpha](alpha-models.md), [risk](risk-models.md) and
[cost](transaction-costs.md) inputs. Too much weight on the opportunity risks ruin. Too much on
risk gives up returns. Too much on costs means never trading.

### Rule-based
- **Equal position weights:** sensible when you trust only the forecast's direction. Narang notes
  two benefits. It doesn't put the most money on the most extended "strongest" signals
  ([adverse selection](adverse-selection.md)), and it caps the damage from bad data (a price quoted
  in pence instead of pounds).
- **Equal risk weights:** size inversely to volatility. It is backward-looking, so it is caught out
  when calm names suddenly turn volatile (banks in 2008).
- **Alpha-weighted:** size by signal strength within caps. It focuses on making money, but momentum
  books built this way hold their largest positions right at reversals.
- **Decision trees:** ordered rules. They can be simple or very elaborate.
- A cost check fits into any of these: set the forecast to zero when expected return is below
  expected cost.

### Optimizers
See [optimizers](optimizers.md). They suit *relative* strategies that already depend on stable
relationships.

### Which to use
Directional bets on single instruments, a set of independent bets, suit rule-based sizing with
risk caps and cost thresholds. The output in every case is a target portfolio, and the difference
from current holdings is the list of trades.

**For this agent:** see [agent: portfolio](agent-portfolio.md).

**Related:** [Portfolio optimizers](optimizers.md) · [Risk models](risk-models.md) · [Transaction cost models](transaction-costs.md) · [Agent: portfolio construction](agent-portfolio.md)
