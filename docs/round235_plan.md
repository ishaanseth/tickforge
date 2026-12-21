# Round 235 plan: the Nifty Next 50 against the Nifty after foreign selling

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Foreign portfolio investors hold far more of India's largest companies than of the next tier, which domestic funds
and households own more of. When foreigners sell, the pressure falls mostly on the largest shares, so the next tier
should hold up better in the month after heavy foreign selling and do worse after heavy buying. Rounds 93, 183, 190
and 191 used foreign flows to time the Nifty as a whole and round 6 tested the Nifty Next 50 with momentum rules; foreign
flows as a sign for the next tier against the top 50 have not been tested. The idea is this project's own reasoning,
written before any look, so it is idea 325, with a real fit.

## The bar (METHOD rule 4)

324 tests so far; round 235 adds 1 idea, so **325 tests**, and the bar is **0.05 / 325 = 0.000154**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 183's NSDL daily FPI equity net investment through the stock exchanges, summed over each calendar month's
  reporting dates before the month's last NSE trading day t (rule 2).
- Round 6's Nifty Next 50 index and hedged book.

## The rule (fixed now)

From the close after t, hold the Nifty Next 50 basket against a Nifty futures short of the same value while the
month's foreign equity flow is below the median of the previous 24 months (at least 20 needed), and nothing otherwise,
until the next month-end; round 6's costs. Judged beyond the Nifty with the fit-year beta, frozen.

**Grid:** the median of the previous 24 months, or zero (hold after any month of net foreign selling). 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2012 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

Nothing: rounds 6 and 183's files.
