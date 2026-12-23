# Round 262 plan: the 9:20 short straddle on Nifty and Bank Nifty options

Written and committed before any option price was used to compute a return. The only things looked at so far are
the files' layout, their date range and how many days and strikes each file covers.

## Where the idea comes from

Selling an at-the-money straddle at 9:20 and buying it back before the close, with a stop on each leg, is the most
taught intraday option strategy among Indian traders on YouTube, X and Reddit ("9:20 straddle"). It collects the
time decay of a day and loses when the index trends.

## Data

The Hugging Face dataset `thetrademarkk/india-index-options-1m` (CC BY-NC 4.0, offered for educational use;
Ishaan allowed the site on 23 December 2026): 1-minute bars of the Nifty and Bank Nifty spot index (24 May 2021 to
2 July 2026) and of their option contracts, one file per expiry (Nifty weekly, 267 expiries to 4 August 2026; Bank
Nifty monthly, 62 expiries). The bars are not copied into this repo. Coverage of far strikes is partial, which is why
the data check below asks for the at-the-money strikes only. One Bank Nifty file (expiry 28 July 2026) would not
download; it falls after the test ends.

**Split.** The data start in May 2021, so the usual fit (years before 2021) is impossible. This round fits on June 2021
to December 2023 and tests once on **January 2024 to June 2026** (30 months). The test years overlap earlier rounds'
test years; no idea here was chosen from those results.

## The rule

On each trading day, using the nearest expiry on or after that day (Nifty weekly, Bank Nifty monthly):

1. At the close of the 9:20 bar, read the spot index, take the at-the-money strike (nearest 50 for Nifty, 100 for Bank
   Nifty) and sell its call and put at the close of their 9:20 bar (or the last bar from 9:16 to 9:20). No fill at the
   opening auction.
2. Each leg has its own stop at the entry price times (1 + s). A leg is bought back at the first later bar whose high
   reaches the stop, at the stop or that bar's open if higher. Missing minutes are not checked (a slight flattery,
   noted with the results).
3. A leg not stopped is bought back at the close of the 15:15 bar (or the last bar from 15:00 to 15:15).

A day's return is the profit in index points, after costs, divided by the spot at entry: per rupee of the index's
notional for one straddle (margin is a fraction of that, so returns on margin would be several times larger and the
t-statistics the same).

**Costs per leg, each side** (round 7's charges at today's rates): STT 0.15% of the premium on the sale, stamp 0.003% on
the purchase, exchange and SEBI fees with 18% GST, Rs 20 brokerage an order spread over a lot (75 Nifty, 35 Bank
Nifty), and slippage of the larger of 1% of the premium and 0.5 point.

## The ideas (India ideas 363 to 365)

363. **Nifty, every day**, nearest weekly expiry.
364. **Nifty, expiry days only** (the day the weekly contract expires).
365. **Bank Nifty, every day**, nearest monthly expiry.

**Grid:** s in {0.25, 0.5, no stop}. Each idea freezes the setting with the best fit Sharpe among those that qualify
(Newey-West t of at least 2 and more than half the calendar years up); the grid is part of the idea and is not
counted separately, as in earlier rounds.

## Data check (before any fit)

On at least 95% of the fit's trading days for each idea, both at-the-money legs have an entry price and an exit bar
from 15:00 to 15:15.

## The bar

362 India tests before this round, 365 with it: the bar is **0.05 / 365 = 0.000137**, with the 6-month block bootstrap
and the 1.5-times-costs check, on the 30-month test.
