# Round 176 plan: timing the Nifty with market turnover

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Baker and Stein (2004, Journal of Financial Markets, "Market liquidity as a sentiment indicator") found that high
market turnover predicts lower market returns: when irrational investors are active and optimistic, trading is heavy
and prices are too high. Round 175 timed the Nifty with the share of trading taken for delivery; no round has used
the level of trading itself. Trading in Indian shares has grown over the years, so each month is compared with the 24
months before it. This idea was not chosen from a test-year result of this project, so it is idea 266, with a real
fit.

## The bar (METHOD rule 4)

265 tests so far; round 176 adds 1 idea, so **266 tests**, and the bar is **0.05 / 266 = 0.000188**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's panel of NSE share files (October 2007 on) and round 138's daily Nifty futures book with roll costs. The
reading for a month is taken at its last share-file close and traded at the next close (rule 1).

## The signal (fixed now)

For each calendar month: the mean daily rupees traded across all EQ shares, over the month's share-file days (at
least 15 days, otherwise no reading). **Up** when the month's reading is below the median of the previous 24 months'
readings (at least 20 of them), **down** when at or above.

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
