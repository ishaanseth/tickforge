# Round 175 plan: timing the Nifty with the market's delivery share

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

NSE reports for every share each day how much of the traded quantity was taken for delivery; the rest was squared off
within the day, mostly by short-term speculators. Moni and others (2026, Quality and Quantity, "A temporal-fusion-based
speculation index") found that periods of strong speculative pressure in Indian equities come with weaker market
returns, and Baker and Stein (2004) found that high market liquidity and turnover, a sign of irrational investors'
presence, predict lower market returns. A low market-wide delivery share means trading is dominated by intraday
speculation. Round 8 (idea 50) and rounds 26 and 27 used single shares' delivery share; no round has timed the index with the whole
market's. Intraday trading has grown over the years, so each month is compared with the 24 months before it rather
than with all of history. This idea was not chosen from a test-year result of this project, so it is idea 265, with a
real fit.

## The bar (METHOD rule 4)

264 tests so far; round 175 adds 1 idea, so **265 tests**, and the bar is **0.05 / 265 = 0.000189**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's panel of NSE share and delivery files (October 2007 on) and round 138's daily Nifty futures book with roll
costs. The reading for a month is taken at its last share-file close and traded at the next close (rule 1).

## The signal (fixed now)

For each calendar month: over every share-day with a delivery share and at least 10 lakh rupees traded, the
rupee-weighted mean delivery share (at least 10,000 such share-days, otherwise no reading). **Up** when the month's
reading is above the median of the previous 24 months' readings (at least 20 of them), **down** when at or below.

## The book (fixed now)

Long the Nifty future while up; when down, flat or short. Judged beyond the market with the fit-year beta, frozen.

**Grid:** down means flat, or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
