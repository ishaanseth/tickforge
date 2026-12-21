# Round 168 plan: return kurtosis

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Amaya, Christoffersen, Jacobs and Vasquez (2015, Journal of Financial Economics, "Does realized skewness predict the
cross-section of equity returns?") found that the kurtosis of a stock's returns over the past period predicts higher
returns, while skewness predicts lower ones: investors want to be paid for holding stocks prone to extreme moves.
They used intraday returns; with daily share returns the same measure over a quarter is noisier but follows the same
idea. Round 74 tested skewness; no round has used kurtosis. This idea was not chosen from a test-year result of this
project, so it is idea 258, with a real fit.

## The bar (METHOD rule 4)

257 tests so far; round 168 adds 1 idea, so **258 tests**, and the bar is **0.05 / 258 = 0.000194**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 133's split-adjusted share returns matched to stock-futures symbols. A signal read at the close of expiry day t
uses data up to and including day t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

Over the last 63 share-file days ending at t, using days with a return (at least 50): the sample kurtosis
mean((r - mean)^4) / (mean((r - mean)^2))^2. Higher is bought.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought and the n lowest
sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the market with the
fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
