# Round 242 plan: dividend increase news, held for six months or a year

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2015 to
2020 is downloaded from GDELT after this plan is committed; the news for 2021 to 2026 only if a setting qualifies.

## Where the idea comes from (METHOD rule 3)

Round 241's rule failed its data check only because too few companies had dividend-increase news within 60 or 120
days of most expiries (87.0% of months had 3 or more within 120 days, against 90% needed). Michaely, Thaler and Womack
(1995) measured the drift after dividend changes over a whole year, so longer windows are as true to the paper. Round
242 runs round 241's rule with windows of 180 and 365 days. It was chosen after round 241's data check, which looked
at no returns, so it is a new idea (idea 332) with a real fit, and round 241 still counts as a test.

## The bar (METHOD rule 4)

331 tests so far; round 242 adds 1 idea, so **332 tests**, and the bar is **0.05 / 332 = 0.000151**, with the
bootstrap and 1.5-times-costs checks.

## Data, timing and the book

As in [`round241_plan.md`](round241_plan.md): GDELT articles whose web address reads as a dividend increase, round 97's
name map, round 120's event book buying the flagged shares in equal rupees from the close after each expiry to the
next, judged beyond the market with the fit-year beta, frozen. BigQuery returns, for each fit expiry, each share with
an article on UTC days 1 to 365 before it and the age of the latest.

**Grid:** W = 180 or 365 days. 2 settings.

## Data check (before any fit)

At least 90% of fit periods must have 3 or more shares for W = 365, or the round stops; W = 180 is fitted only if it
meets the same test.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

About 0.2 TB for the fit years (about $1.20), dry-run and logged first; about as much again for the test years.
