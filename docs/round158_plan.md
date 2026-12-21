# Round 158 plan: the trend in trading activity

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Haugen and Baker (1996, Journal of Financial Economics, "Commonality in the determinants of expected stock returns")
found that the trend in a stock's trading volume is one of the strongest common predictors of returns across
countries, with a negative sign: shares whose trading has been rising earn less, as rising interest goes with
overvaluation (Lee and Swaminathan 2000 found high-volume shares to be glamour stocks with lower later returns).
Rupee volume rises with the price itself and share volume jumps at splits, so this round measures activity by the
number of trades. Round 18 looked at short bursts of trading and round 132 at trade size; no round has used the
longer trend in activity. This idea was not chosen from a test-year result of this project, so it is idea 248, with
a real fit.

## The bar (METHOD rule 4)

247 tests so far; round 158 adds 1 idea, so **248 tests**, and the bar is **0.05 / 248 = 0.000202**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 132's number of trades per share from the NSE share files (2014 on). A signal read at the close of expiry day t
uses share-file days up to and including t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

Trend = ln(mean daily trades over the last 63 share-file days / mean daily trades over the last 252), using days
with data (at least 50 and 200 of them). The score is minus the trend, so the shares whose trading has fallen most
are bought and those whose trading has risen most are sold.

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
