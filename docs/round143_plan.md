# Round 143 plan: option-quiet against option-active stock futures, held all month

Written and committed before this rule was run on any years beyond rounds 140 to 142's fits, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

On their fit years (2016 to 2020), rounds 140 to 142 found that Indian stock futures with heavy option open interest
against their futures open interest did worse than those with little in the week to each monthly expiry (round 140,
before costs 8% to 13% a year, t about -2.8) and also, a little, in the week after it (round 142). Round 141's
expiry-week-only book paid a full month's costs for one week's holding and missed the line (t 1.96). The plain monthly
book, which holds from the day after one expiry to the next and so covers both weeks, pays the same costs for the
whole month. This round buys option-quiet and sells option-active futures on that monthly book. It is chosen from
rounds 140 to 142's fit results and from nothing in the test years (none of those rounds tested anything), so it is
idea 233. Its fit years overlap the results that suggested it, so its fit says little; only the test counts.

## The bar (METHOD rule 4)

232 tests so far; round 143 adds 1 idea, so **233 tests**, and the bar is **0.05 / 233 = 0.000215**, with the
bootstrap and 1.5-times-costs checks.

## Data, timing and score

Round 142's score with the sign reversed: at each monthly expiry E, minus (option open interest in options expiring
after E over futures open interest in futures expiring after E), both on day E. Higher (quieter options) is bought.
Signals at E's close trade at the next close (rule 1).

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought and the n lowest
sold in equal rupees from the close after E to the next expiry's close, with round 10's costs, judged beyond the
market with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Fit and test

- Fit on expiries July 2016 to December 2020 (round 142's data check applies: the same score on the same days). A
  setting qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most 10% of months
  skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
