# Round 266 plan: trading the Nifty for the rest of the day on early option volume flow

Written and committed before any return was computed. Same data and split as rounds 262 to 264: Hugging Face
1-minute Nifty index and weekly option bars, fit June 2021 to December 2023, one test January 2024 to June 2026.
Follows the rules in [`METHOD.md`](METHOD.md). The only things looked at so far are the files' layout (columns, that
`volume` is each minute's own volume, not a running total) and that some expiry files hold exact duplicate rows.

## Where the idea comes from

Pan and Poteshman (2006, "The Information in Option Volume for Future Stock Prices", Review of Financial Studies)
find that option trading volume carries informed traders' views: names with heavy put buying relative to call
buying do worse over the next days. Indian index options are the most traded options in the world, and much of
the day's informed positioning in Nifty weeklies happens in the first hour. This round asks whether the balance of
early call and put trading volume near the money says which way the index goes for the rest of the day.

It is not shaped by any earlier test. Round 264 tested the morning put-call ratio of open interest (a stock of old
positions) and failed on its fit; this round uses traded volume (new flow) in a different window, standardised
against its own recent history, with its own thresholds fixed here before any look. No earlier round used option
volume.

## The rule (India idea 370)

Each trading day, from the nearest weekly expiry on or after that day (the first expiry file that holds that day):

1. **Clean the bars.** Drop exact duplicate rows, then keep one bar per (minute, strike, call or put); the data check
   reports how many minute-strike keys still had differing duplicates.
2. **Near strikes.** Strikes within 2% of the spot index's close of the 9:20 bar: |strike / spot - 1| <= 0.02.
3. **Flow.** Sum the traded volume of bars stamped 9:16 to 10:00 (inclusive) over the near calls (C) and the near
   puts (P). Flow = (C - P) / (C + P). A day's flow counts only if at least 10 near strikes on each side traded
   (volume above zero) in that window; otherwise the day has no flow and no position.
4. **Standardise.** z = (flow - mean) / standard deviation (ddof 1) of the flow over the previous 40 trading days
   (rows of the index's trading days, today excluded), needing at least 30 of those days with a flow.
5. **Position from the close of the 10:00 index bar to the close of the 15:15 index bar:** follow the flow (long if
   z > 1, short if z < -1, else flat). The one grid setting is the opposite direction (fade: short if z > 1, long if
   z < -1), chosen on the fit years by best Sharpe among settings that qualify.
6. **Return:** the spot index's move over that window (the data have no futures; intraday, the near future moves with
   the spot), less round 255's Nifty futures round trip `r255.round_trip(0.0002)` (STT, stamp, fees and 0.02%
   slippage a side) on each day with a position. A gross fit (no costs) is saved beside it.

The signal's last bar (stamped 10:00) closes at the same moment as the index bar the trade enters at, as in rounds
262 to 264; an order placed on that reading fills a few seconds later at a price that is, on average, the same.

## Data check (before any fit)

On at least 95% of the fit's trading days, at least 10 near strikes (step 2) traded in the 9:16 to 10:00 window on
each side. If this fails, the round stops with no fit.

## The bar

India idea 370: **0.05 / 370 = 0.000135**, with the 6-month block bootstrap and the 1.5-times-costs check. Qualify
with a Newey-West t of at least 2 and more than half the calendar years up. Only a setting that qualifies on the fit
is tested, once, on January 2024 to June 2026.
