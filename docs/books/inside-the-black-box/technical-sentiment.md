# Technical sentiment

[Inside the Black Box](index.md)

**Idea:** price, volume, volatility and options activity show how investors feel, and that feeling
predicts returns.

**Examples:**
- put/call volume, or put/call implied volatility against its normal ratio;
- trading volume and turnover;
- the shape of the order book at very short horizons.

**Caution:** there is no agreed economic story. High sentiment can mean "overbought" or
"supported". Most research Narang has seen uses it as a contrarian signal, and the most common
use is as a [conditioning variable](conditioning-variables.md), for example trusting a trend only
when volume is high.

**For this agent:** relative volume (rvol) is used exactly that way, as a gate on breakouts. See
[agent: alpha](agent-alpha.md).

**Related:** [Conditioning variables](conditioning-variables.md) · [Trend following (momentum)](trend-following.md)
