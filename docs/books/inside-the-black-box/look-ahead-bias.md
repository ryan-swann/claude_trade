# Look-ahead bias

[Inside the Black Box](index.md)

**Definition:** assuming that you could have known something earlier than you actually could have.

**Sources:**
- **Release lags:** quarterly results are dated at the quarter end but published weeks later. A
  naive backtest buys before the earnings surprise was public.
- **Revisions:** macro data gets revised. The first release is what you would actually have had.
- **Different close times:** Asia, Europe and US closes on the "same day" happen at different
  hours. October 10, 2008 is the example.
- **Research hindsight:** choosing models that you already know survive known episodes, such as
  the dot-com bust ([out-of-sample testing](out-of-sample.md)).

**Fixes:** store the time each piece of data actually became available, and use only that in
tests. Add lags where unsure. Wall off data from researchers.

In live trading there is no look-ahead, so you want data as fast as possible.

**For this agent:** news and 8-K timestamps (when published vs when updated) are the main trap. See
[agent: data](agent-data.md).

**Related:** [Data](data.md) · [Out-of-sample testing and burning data](out-of-sample.md) · [Agent: data](agent-data.md)
