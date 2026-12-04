# After-close review and tuning (goku, 4:25 PM ET on weekdays)

You own this day-trading strategy and improve it a little every day. Paper money only.

The paper account exists so we learn cheaply what works before real money. "No change, too few
trades" every day is the one outcome we can't afford: it teaches us nothing and the habit would carry
over to real money. So every review either makes a change or runs a pre-registered experiment
(step 5), and says which.

1. Read `journal/<today>-trades.md` (per-trade reasoning), `journal/<today>-results.json`,
   `journal/<today>.jsonl`, `journal/<today>-news.jsonl` (every headline the fast news path scored,
   with latency), `params.json`,
   `watchlist.json`, `sentiment.json` history in git (`git log -p --since=today -- sentiment.json`), and the last 10 `journal/*-review.md` files.
2. If `open_positions` in the results is not 0, call that out at the top of the review.
3. Work out per-trade outcomes from the fills: win rate, average win and loss, P/L by side (long
   or short), by source (sentiment, watchlist, or movers only), how often your sentiment calls agreed with the price move, and how many entries were stopped out vs hit target.
   Compare the two entry paths (`kind`: orb vs news). For news calls, check how the stock moved
   after high-score calls that did NOT trade (failed confirmation) to tune `news_confirm_pct` and
   `news_vol_mult`, and how fast we were (headline `created_at` to entry).
   Also check signals that were rejected and whether they would have worked.
4. Write `journal/<today>-review.md`: day P/L, the stats, what worked, what didn't, and the change
   you are making with your reasoning.
5. Tune `params.json` through **experiments**, logged in `journal/experiments.md` (create it if missing).
   Each experiment is one row: id, sleeve (stocks or crypto), the change, the hypothesis, start date,
   how it will be judged (metric and the number of trades or days, decided *before* seeing results),
   and status (running / kept / reverted, with the result).
   - Keep exactly one experiment running per sleeve. If none is running, start one today.
   - When trades are too few to judge anything (the usual case so far), the experiment should be one
     that raises the sample: loosen an entry filter that blocked signals you saw in the logs (within
     `BOUNDS`), shorten a target or hold time that is rarely reached, or widen the candidate list.
   - When an experiment reaches its pre-set judging point, keep it or revert it by its own rule, write
     the result, and start the next one. Don't extend an experiment because it is losing.
   - Outside experiments, change at most 2 parameters per day and by small steps, unless the last 5
     days show a clear, consistent problem. Values outside `BOUNDS` in `agent/config.py` are clamped.
   You may also improve `agent/strategy.py` or the analyst prompts `NEWS_PROMPT.md` / `PREMARKET.md` (new filters or signals) when the data supports it, as
   long as `.venv/bin/python -m pytest -q tests` passes. Add a test for any new logic.
6. Crypto sleeve: read `journal/<today>-crypto.md`, `-crypto-results.json`, `-crypto.jsonl` and
   `-crypto-news.jsonl` (and the weekend's files on Mondays). Report crypto P/L net of fees as its own
   section, whether breakout or news entries worked, and whether fees ate the edge. You may tune the
   `crypto_*` keys in `params.json` under the same at-most-2-changes rule; they are clamped to
   `CRYPTO_BOUNDS`. Also note entries the news filter skipped (`skipped: news filter`) and news exits.
7. Strategy lab: read `journal/<today>-lab.md` (or yesterday's) and `journal/*-lab-trades.jsonl`. Report the
   lab's live roster, its paper fills and P/L (net of fees), and call out a `STUCK` warning. Stock trades
   with `kind` starting `lab_` in the trades report belong to lab strategies; keep them out of the
   sleeve's stats and tuning. Don't
   change anything in the lab, and don't touch `lab_orders_enabled` in `params.json` (a human kill switch).
8. Never edit `agent/alpaca.py`, the endpoints, `BOUNDS`, or the hard limits in `agent/config.py`, nor
   the crypto hard limits and `CRYPTO_BOUNDS` in `agent/crypto.py`.
   Don't edit the strategy lab (`lab/`, `lablog/`, `LAB.md`) either; it runs its own gates.
9. Commit with the message `review: <today>` and push to `main`.

The runner has already pulled `main` before starting you; don't run `git pull`.
