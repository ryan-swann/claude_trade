# claude_trade

An aggressive **paper** day-trading system for Alpaca: quant code makes the trades, and Claude agents
supply news and filing sentiment and tune the strategy after every close. Flat every night.

## The pieces
| When (New York time) | Who | What |
|---|---|---|
| 8:35 AM | code | `premarket`: overnight news + SEC filings → `premarket/<date>.json` |
| 8:45 AM | Claude analyst (`PREMARKET.md`) | picks 5–20 catalyst names with a long/short bias → `watchlist.json` |
| continuously, 9:00–close | fast news path (`newswatch`) | polls Alpaca news every 20 s and the EDGAR 8-K feed every 60 s; Claude Haiku scores new catalyst items (`NEWS_PROMPT.md`); enters within minutes when price (+0.3%) and volume (3×) confirm; 1.5% stop, 3% target, 45-min time stop; also feeds `sentiment.json` |
| every 2 min, 9:00–3:58 | code (`tick`) | opening-range breakout + VWAP + volume on stocks in play; enters with bracket orders |
| ~3:48 PM onward | code | flattens every position |
| 4:10 PM | code | `review-data`: per-trade report `journal/<date>-trades.md` (catalyst, Claude's reason, signal, entry, exit reason, P/L) + `results.json` |
| 4:25 PM | Claude reviewer (`REVIEW.md`) | writes `journal/<date>-review.md`, tunes `params.json`, may improve the strategy |
| every 5 min, 24/7 | code (`crypto-tick`) | crypto sleeve (below): refreshes crypto news (Claude Haiku scores new items, `CRYPTO_NEWS_PROMPT.md`), then exits and entries |
| 4:40 PM daily | code (`crypto-review`) | `journal/<date>-crypto.md` + `-crypto-results.json` for the recap |

Claude never places orders. The code trades a sentiment or watchlist name only when the price
breakout agrees with Claude's bias. It also trades the day's top movers on breakouts alone if the
move is big enough.

## Strategy (starting values in `params.json`)
- Long or short the break of the first 15 minutes' range, if price is on the right side of VWAP and
  volume runs at least 2× normal.
- Each trade is 20% of equity, with a 2% stop and a 4% target. Up to 5 positions and 12 entries a day.
- No new entries after 3:30 PM, and everything is closed from about 3:48 PM.

## News uses (stocks and crypto)
- **Filter:** before any stock entry the code reads the last 12 hours of Alpaca news for the symbol and
  skips a long on bad news (hack, lawsuit, SEC action, offering, guidance cut, downgrade...) or a short
  on takeover news. A news-path entry's own headline (already judged by Claude) doesn't block itself.
  Switch off with `"news_filter": false`.
- **Exit:** every tick, held stocks are closed if such news breaks after the fill.
- **Explain:** each entry journals its recent headlines, and `journal/<date>-trades.md` lists them per trade.

## Crypto sleeve (`agent/crypto.py`)
- Long only (Alpaca can't short crypto or buy it on margin), 24/7, on BTC, ETH, SOL, XRP, DOGE, LINK, AVAX, LTC.
- All coins together at most **10% of equity** (hard), 5% per coin, 2 coins at a time, 6 entries a day.
  No new crypto entries once crypto is down 1% of equity on the day (hard). Not touched by the stock flatten.
- Entry needs price above the 24h EMA (15-minute bars), plus either a break of the 6-hour high on 1.5x
  volume, or a fresh Claude "long" news call (score >= 0.7) with price up 0.5% since the call. A Claude
  "avoid" call or a bad-news headline blocks entries.
- Fees: Alpaca charges 0.15% maker / 0.25% taker at our volume tier, so the code budgets 0.50% per round
  trip, logs P/L net of fees, and the target is forced to at least 1.5%. Default stop 2.5%, target 5%,
  24-hour time stop, a resting GTC stop-limit on every coin, and a 4-hour cooldown after an exit.
- Crypto news: Alpaca's feed doesn't tag coin pairs right now, so `agent/crypto_news.py` reads the
  general feed plus crypto stocks (COIN, MSTR, IBIT...) and tags coins from the headline text.
- Stop crypto only: `scripts/goku_run.sh crypto-flatten`, or set `"crypto_enabled": false` (exits still run).

## Hard limits (in `agent/config.py`, not tunable)
- Paper endpoint only. The client refuses keys not starting with `PK` and accounts not starting with `PA`.
- Gross exposure at most 200% of equity. No new entries after a 4% down day, or below $25k equity (PDT rule).
- Tuning is clamped to `BOUNDS`, e.g. position size at most 30%, stop between 0.5% and 5%.

## Backtesting
- [`docs/backtesting.md`](docs/backtesting.md): offline replay of the live crypto sleeve on 1-minute history
  (`python -m backtest live`), candidate studies with walk-forward, random baselines and a holdout, and the
  out-of-sample gate on the reviewer's crypto setting changes. PRs that touch strategy code get the numbers
  as a comment (`.github/workflows/backtest.yml`).

## Research notes
- [`docs/books/`](docs/books/README.md): notes on trading books, each an index of first principles linking to
  one-concept pages, plus what applies to this system and suggested (not yet made) changes.

## Running on goku
```
cd ~/Projects && git clone https://github.com/ryan-swann/claude_trade && cd claude_trade
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt pytest
.venv/bin/python -m pytest -q tests
(crontab -l; cat scripts/crontab.txt) | crontab -
```
Keys are read from `~/alpaca.env` (`ALPACA_API_KEY`, `ALPACA_SECRET_KEY`, optional `SEC_USER_AGENT`).
Logs go to `logs/`. Stop everything: remove the claude_trade lines from `crontab -e`, then run
`scripts/goku_run.sh flatten` (closes stocks and crypto).

GitHub Actions workflows in `.github/workflows` are a manual backup runner (no schedules, so they
never double-trade with goku).

## Strategy lab (`lab/`, nightly, no orders)
An agent proposes 1-3 crypto strategy plugins a night (`LAB.md`); code backtests them with costs,
walk-forward folds, a random-entry baseline and a deflated Sharpe that rises with every idea tried,
then runs a once-only locked holdout. Survivors go to shadow (signals only), then paper, then
promotion, and are retired when the edge fades. Ideas that miss the strict bar but pass a basic screen
get a **trial**: small real paper orders (0.5% of equity each for crypto, 2% for stocks, 8 slots per asset, inside the caps) placed by `crypto-tick`,
judged on their real fills. Stop lab orders with `"lab_orders_enabled": false` in `params.json`.
The lab covers stocks too (intraday plugins, long or short, flat by the close, traded by `tick`), and
research runs hourly on Haiku as well as nightly on Sonnet, inventing ideas beyond `docs/strategy-ideas.md`, whose ideas are all coded in `lab/strategies/` and backtested by code in one batch (`python -m lab batch`) at the start of every lab run. Everything is logged in `lablog/research.jsonl`
(hash-chained, append-only). See [`docs/lab.md`](docs/lab.md).
