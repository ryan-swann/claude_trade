# Reddit day-trading strategy backtests (Nov 2026)

Quick tests of the bar-testable ideas from a Reddit list of 24 day-trading strategies.
Data: Alpaca SIP 5-minute bars incl. extended hours, Sep 1 - Nov 26 2026, SPY QQQ NVDA TSLA AMD META COIN
(61 sessions x 7 names), plus SPY around 15 FOMC statements (Jan 2025 - Oct 2026, in `fomc.py`).
Costs: 4 bp per round trip (10 bp in extended hours). No commissions. Results: `results.json`, `fomc.csv`.

- `fetch.py` pulls fresh bars on goku (read-only data calls) into `bars5.pkl`.
- `bt.py` runs every test; `rob.py` checks the 1H EMA trend filter by half-sample and EMA length.
- 1-2 minute setups are approximated with 5-minute bars. Three months is a small sample: treat
  everything here as a screen, not proof. Nothing here places orders or touches the live agent.
