# Strategy ideas backlog

A working list for the lab's research agent (`LAB.md`). Each idea is one plugin. Before coding one,
check the brief (`runs/lab-brief.md`) to see whether it, or something close, was already tried. Use the round values
given; don't tune them. Humans add ideas here; the agent doesn't.

**Status (2026-12-06):** every idea below is coded as a file in `lab/strategies/` (S9 and S12 as separate long and short
files; C1 as `selloff_rebound_quiet_1h`, C7 as `alt_wick_reversion`, C9 as `high_volume_up_bar_continuation`) and is
backtested by code in one batch (`python -m lab batch`, run at the start of every lab run; no model calls). Every one
that passes the trial screen is submitted and goes to the trial lane. To add an idea, add a row here *and* its file in
`lab/strategies/`: the next lab run tests it. The research agent invents ideas that are not on this list.

Plugin reminders: `entries(df)` returns True on the bar *after which* you want to enter (the engine fills
at the next bar's open). Stock bars carry a `session` column (New York date): group by it for anything
that resets daily (VWAP, the open, the opening range, cumulative volume). Entries are only taken 9:35 AM
to 3:30 PM ET, and every stock position is closed by about 3:45 PM ET. Stock costs are 0.05% per side.
Crypto costs are 0.30% per side, so a crypto idea needs moves of several percent.

## Stocks (5Min / 15Min, universe.txt, long or short, flat by the close)

| # | Name idea | Side | Rule (round values) | Why it might work | Source |
|---|---|---|---|---|---|
| S1 | vwap_reversion_long | long | Price closes more than 1.5% below the session VWAP after 10:30, and the bar closes above its open. Stop 1%, target 1%, hold up to 12 bars (5Min). | Large caps rarely stray far from VWAP intraday; institutions benchmark to it. | Narang, mean reversion |
| S2 | vwap_reversion_short | short | Mirror of S1: more than 1.5% above VWAP, red bar. | Same, short side. | Narang |
| S3 | gap_fade_down | long | Today's open is more than 2% below yesterday's close (use the session column), first 15 minutes don't make a new low, enter at 9:45. Stop 1.5%, target 1.5%. | Overnight gaps on no news partially fill as liquidity returns. | Paleologo, microstructure |
| S4 | gap_fade_up | short | Mirror of S3 on gaps up more than 2%. | Same. | Paleologo |
| S5 | gap_and_go | long | Gap up more than 2% and the first 30-minute range breaks to the upside. Stop at 1.5%, target 3%. | The opposite of S3: strong gaps on news trend. Test both and let data decide. | trading folklore, ORB family |
| S6 | orb_30_with_trend | long | 30-minute opening range breakout, only when the prior 5 sessions' closes are rising (close > close 5 sessions ago). Stop 1%, target 2%. | Our live ORB with a slower window and a trend filter; separates the ORB idea from its settings. | live strategy, Narang trend |
| S7 | orb_fail_reversal | short | Price breaks above the 15-minute opening range high, then closes back inside the range within 3 bars. Stop 1%, target 1.5%. | Failed breakouts trap late buyers. | trading folklore |
| S8 | power_hour_momentum | long | At 2:30 PM ET, the stock is up more than 1% on the day and above VWAP. Hold to the close. Stop 1%. | Late-day flows (index rebalancing, momentum funds) tend to push winners into the close. | intraday momentum literature (Gao et al.) |
| S9 | first_half_hour_predicts_last | long/short | Sign of the 9:30-10:00 return predicts 3:00-3:45. Enter at 3:00 in that direction if it was more than 0.5%. | Documented "intraday momentum" effect in index ETFs and large caps. | Gao, Han, Li, Zhou (2018) |
| S10 | rsi2_oversold_intraday | long | 15Min bars: 2-period RSI under 5 and price above the 20-session average close. Stop 1.5%, target 1%. | Short-term oversold in an uptrend reverts (Connors-style). | Connors |
| S11 | volume_spike_continuation | long | A 5Min bar with volume more than 4x its session-to-date average and a close in its top 20%, above VWAP. Stop 1%, target 2%. | Volume spikes mark information arrival; price drifts with it. | Narang, data-driven alphas |
| S12 | midday_range_breakout | long/short | Break of the 11:30-1:30 range after 1:30. Stop at the other side of the range, target 2x range. | Lunch ranges compress; the afternoon break carries. | trading folklore |
| S13 | quiet_drop_reversion | long | Down more than 1% in the first hour on volume under its 20-session average for that hour. Enter at 10:30. Stop 1%, target 1.5%. | Low-volume drops in large caps carry little information and revert. | Paleologo |

## Crypto (15Min / 1Hour / 4Hour, long only, 24/7)

| # | Name idea | Rule | Why | Source |
|---|---|---|---|---|
| C1 | selloff_rebound (done several times) | Revisit only with a new angle, e.g. require the fall to happen on falling volume. | Live in trial if PR #9 merged. | Narang |
| C2 | uptrend_pullback (promising, 12-04) | Price above the 90-day mean, 3-day fall of more than 2 standard deviations. Try a 1Hour version with a tighter 4% stop. | +0.39%/trade, p = 0.04 on the 4Hour version. | Narang |
| C3 | asia_session_drift | Enter at 00:00 UTC if the prior 24h return is positive, exit at 08:00 UTC. | Time-of-day drift around the Asian open. | seasonality literature |
| C4 | weekend_low_vol_breakout | Break of the Friday 20:00 to Sunday 20:00 UTC range on Sunday night or Monday. | Thin weekend ranges break with Monday flows. | |
| C5 | vol_compression_breakout_1h | Bollinger bandwidth (20, 2) in its lowest 10% of the past 30 days, then a close above the upper band. | Compression precedes expansion. | Wilmott, volatility |
| C6 | trend_filter_breakout | 4Hour close above the 50-bar high only when the 200-bar EMA is rising. | The trend filter the failed weekly_high_trend lacked. | trend following |
| C7 | btc_like_alt_reversion | 1Hour: alt drops more than 3 standard deviations of its hourly returns in one bar, close back above the bar's midpoint. | Liquidation wicks revert. | |
| C8 | month_start_flow | Enter on the first day of the month at 00:00 UTC, hold 72 hours. | Month-start inflows (ETF, payroll). | seasonality |
| C9 | high_volume_up_day_continuation | 4Hour bar up more than 3% on more than 2x average volume, enter next bar, hold 72 hours. | Information-driven moves continue. | Narang |

Ideas that need more than one symbol's bars (cross-sectional momentum, pairs, BTC leading alts) can't be
plugins yet; note them in your end-of-run summary if you think they're worth building.
