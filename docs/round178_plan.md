# Round 178 plan: timing the Nifty with average stock variance

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Goyal and Santa-Clara (2003, Journal of Finance, "Idiosyncratic Risk Matters!") found that the average variance of
individual stocks' returns over a month predicts higher market returns the next month, while the market's own
variance does not: investors who cannot diversify demand a premium when stock-specific risk is high. Round 152 used
the cross-sectional spread of monthly returns and round 177 average skewness; no round has used the average of each
stock's own variance. This idea was not chosen from a test-year result of this project, so it is idea 268, with a
real fit.

## The bar (METHOD rule 4)

267 tests so far; round 178 adds 1 idea, so **268 tests**, and the bar is **0.05 / 268 = 0.000187**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's panel of split-adjusted NSE share returns (October 2007 on) and round 138's daily Nifty futures book with
roll costs. The reading for a month is taken at its last share-file close and traded at the next close (rule 1).

## The signal (fixed now)

For each calendar month: every share with at least 15 daily returns in the month, every move under 50% in size, and
median daily rupees traded of at least 10 lakh; each share's variance of its daily returns in the month (mean squared
deviation); average variance = the equal-weighted mean across those shares (at least 500, otherwise no reading).
**Up** when the month's average variance is above the median of all earlier months' (at least 24 of them), **down**
when at or below.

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
