# Round 154 plan: the busy month a year ago

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Frazzini and Lamont (2007, "The Earnings Announcement Premium and Trading Volume") found that US stocks earn more in
the months in which they are expected to announce earnings, and that the effect is strongest where volume is
expected to jump: the attention around an announcement draws in buyers. They predict the announcement month from the
same month a year before. NSE share files carry no results dates, but a company's results usually fall in the same
weeks each year and bring its busiest trading. This round therefore predicts a busy month from trading a year
earlier: a share whose trading a year ago was heaviest in the weeks that line up with the coming holding month is
expected to report then. Round 21 tested calendar effects, round 54 the dividend month, and round 145 tried results
news; no round has used last year's trading calendar. This idea was not chosen from a test-year result of this
project, so it is idea 244, with a real fit.

## The bar (METHOD rule 4)

243 tests so far; round 154 adds 1 idea, so **244 tests**, and the bar is **0.05 / 244 = 0.000205**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 132's rupees traded per share from the NSE share files (2014 on). A signal read at the close of expiry day t
uses share-file days up to and including t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

Take the last 252 share-file days ending at t. Let A be the first 21 of them, the weeks that line up, a year back,
with the coming holding month. Score = 12 x (rupees traded in A) / (rupees traded in all 252 days), using days with
data; A needs at least 15 such days and the year at least 200. Higher is bought.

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
