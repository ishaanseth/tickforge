# Round 139 plan: the Nifty after low tail risk

Written and committed before this rule was run on any years beyond round 138's fit, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 138 measured each month's tail risk across all NSE shares (Kelly and Jiang 2014) and held Nifty futures after
high readings. On its fit years, 2010 to 2020, that lost 8.3% to 16.9% a year beyond the market with Newey-West t of
about -3.3: in India, months with a fat left tail across shares were followed by weak Nifty months. This round takes
the opposite rule as a new idea, chosen from round 138's fit result and from nothing in the test years (round 138
tested nothing). Its fit is the same years, so its fit qualifies by construction and says nothing new; only the test
counts. A plausible reason for the sign: in a market where many shares are small and retail-held, a month of crashes
in the cross-section marks stress that keeps going (as in momentum after crashes), rather than a premium for bearing
it. It is idea 229.

## The bar (METHOD rule 4)

228 tests so far; round 139 adds 1 idea, so **229 tests**, and the bar is **0.05 / 229 = 0.000218**, with the
bootstrap and 1.5-times-costs checks.

## Data, timing and the signal

As round 138 (`scripts/round3/r138.py`), unchanged: the Hill estimator of the left tail of the month's pooled daily
returns, read at a month's last close against the median of all earlier months, traded at the next close.

## The book (fixed now)

Round 5's daily Nifty futures book with round 138's roll costs: position +1 while the latest reading is **low**
(at or below the median); otherwise 0 (setting "flat") or -1 (setting "short"). Judged beyond the market with the
fit-year beta, frozen.

**Grid:** high readings flat or short. 2 settings.

## Fit and test

- Fit on January 2010 to December 2020 (round 138's data check applies). A setting qualifies with a Newey-West t of at
  least 2, more than half the calendar years up and at most 10% of months without a reading; the best fit Sharpe is
  frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
