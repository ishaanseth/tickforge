# Round 226 plan: the Nifty and Bank Nifty skew premiums held together

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Rounds 219 and 224 sold the monthly put x below the index and bought the call x above it, on the Nifty and on the Bank
Nifty. On the fit years (2009 to 2020) each made money beyond its own index in 9 or 10 of 12 years but fell short of
a Newey-West t of 2 (219: t 1.75 at x = 3%; 224: t 1.66). Neither was tested, so their test years have not been looked
at. Holding the two together may average away some of each one's noise. The idea is chosen from those two rounds'
fit-year results, so it counts as a test (idea 316), and its fit is a check, not evidence.

## The bar (METHOD rule 4)

315 tests so far; round 226 adds 1 idea, so **316 tests**, and the bar is **0.05 / 316 = 0.000158**, with the
bootstrap and 1.5-times-costs checks.

## The book (fixed now)

Each monthly expiry, half a rupee of notional in round 219's Nifty trade and half in round 224's Bank Nifty trade, with
the same x, each with its own costs and timing as in those rounds. Each half is judged beyond its own index (the Nifty,
the Bank Nifty, each less round 5's carry) with its own fit-year beta, frozen; the book's return is the sum of the two
halves. A half that its round would skip that month earns zero.

**Grid:** x = 3% or 5%. 2 settings.

## Data check

At least 90% of fit months must have both halves priced; otherwise the round stops.

## Fit and test

- Fit on monthly expiries January 2009 to December 2020. A setting qualifies with a Newey-West t of at least 2, more
  than half the calendar years up and at most 10% of months with a half skipped; the best fit Sharpe is frozen with
  both betas.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

Nothing: rounds 7 and 224's option files and round 5's index closes.
