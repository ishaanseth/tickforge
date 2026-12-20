# Round 138 plan: timing the Nifty with cross-sectional tail risk

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Kelly and Jiang (2014, Review of Financial Studies, "Tail Risk and Asset Prices") estimate each month's tail risk from
the pooled cross-section of daily share returns: the Hill estimator applied to the returns below the month's 5th
percentile. High tail risk predicts high market returns over the following months in US data from 1963, because
investors demand to be paid for bearing it. No round has measured tail risk from the cross-section of NSE shares;
index-timing rounds used India VIX, the variance risk premium, flows and yields. This idea was not chosen from a
test-year result of this project, so it is idea 228, with a real fit.

## The bar (METHOD rule 4)

227 tests so far; round 138 adds 1 idea, so **228 tests**, and the bar is **0.05 / 228 = 0.000219**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 8's split-adjusted daily returns of every NSE share (October 2007 on) and rupees traded. Each month, the pool
  is every share-day with at least Rs 10 lakh traded and an absolute return below 50%.
- The Nifty and round 5's Nifty futures returns and costs from `data/india/`.
- The tail measure for a calendar month is read at the close of its last trading day t; the position changes at the
  close of the next trading day (rule 1) and is held until the next change.

## The signal (fixed now)

u = the 5th percentile of the month's pooled daily returns; tail risk = the mean of log(r / u) over pooled returns
r below u (both negative), needing at least 500 such returns. **High** when tail risk is above the median of all
earlier months' values (at least 24 of them).

## The book (fixed now)

Round 5's daily Nifty futures book (`r5common.close_to_close`): position +1 while the latest reading is high; otherwise
0 (setting "flat") or -1 (setting "short"). Each change, and each roll, pays round 5's Nifty costs. Judged beyond the
market with the fit-year beta, frozen.

**Grid:** low readings flat or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
