# Round 177 plan: timing the Nifty with average skewness

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Jondeau, Zhang and Zhu (2019, Journal of Financial Economics, "Average skewness matters") found that the average
skewness of individual stocks' daily returns over a month predicts lower market returns over the next month, in the US
and in other markets, and better than the market's own skewness or volatility: when many stocks have had lottery-like
upward jumps, investors chasing them have pushed prices too high. Round 74 used single stocks' skewness and round 138
the left tail of pooled returns; no round has timed the index with average skewness. This idea was not chosen from a
test-year result of this project, so it is idea 267, with a real fit.

## The bar (METHOD rule 4)

266 tests so far; round 177 adds 1 idea, so **267 tests**, and the bar is **0.05 / 267 = 0.000187**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's panel of split-adjusted NSE share returns (October 2007 on) and round 138's daily Nifty futures book with
roll costs. The reading for a month is taken at its last share-file close and traded at the next close (rule 1).

## The signal (fixed now)

For each calendar month: every share with at least 15 daily returns in the month, every move under 50% in size, and
median daily rupees traded of at least 10 lakh; each share's sample skewness of its daily returns in the month
(mean of cubed deviations over the cubed standard deviation); average skewness = the equal-weighted mean across those
shares (at least 500 of them, otherwise no reading). **Up** when the month's average skewness is below the median of
all earlier months' (at least 24 of them), **down** when at or above.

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
