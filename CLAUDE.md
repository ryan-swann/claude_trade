# claude_trade

Paper day-trading system for Alpaca. See README.md for the pieces.
Hard rules:
- Paper only. Never edit `agent/alpaca.py` guards, the endpoints, `BOUNDS`, or the hard limits in `agent/config.py`.
- Claude agents never place orders. Only `python -m agent tick` / `flatten` / `crypto-tick` / `crypto-flatten` trade.
- Never edit the crypto hard limits (`MAX_ALLOC_PCT`, `MAX_DAILY_LOSS_PCT`, `TAKER_FEE`, `MIN_TP_FEE_MULT`, `CRYPTO_BOUNDS`) in `agent/crypto.py`.
- Never commit secrets (`~/alpaca.env`, `.env`).
- Tests: `.venv/bin/python -m pytest -q tests` (or `python3 -m pytest -q tests`).
- Strategy lab: the nightly research agent may only add files under `lab/strategies/`. Never edit `lab/limits.py`, `lab/gates.py`, `lab/guard.py`, `lab/protected.lock.json`, or anything in `lablog/` by hand.
