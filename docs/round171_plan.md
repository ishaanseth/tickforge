# Round 171 plan: the four weak signals combined, ranked against beta

Written and committed before this rule was run on any years beyond round 170's fit, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 170 averaged the ranks of four weak stock-futures scores. On 2016 to 2020 it made 21.7% a year beyond the market
with 10 a side, just short of qualifying (t 1.99), with a fit-year beta of -0.44. Three earlier books with betas near
-0.5 (rounds 143, 156 and 166) qualified on these years and failed their tests, which suggests those years paid books
that sold high-beta shares. This round keeps round 170's combined score but ranks it against beta, as round 167 did:
each period the combined score is regressed across stocks on their 252-day betas and only the residual is used. It
was chosen from round 170's fit and the betas of the three failed books, and from nothing in the test years for this
score (round 170 tested nothing). Its fit uses round 170's years, so it says little; only the test counts. It is
idea 261.

## The bar (METHOD rule 4)

260 tests so far; round 171 adds 1 idea, so **261 tests**, and the bar is **0.05 / 261 = 0.000192**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

As round 170, plus round 133's split-adjusted share returns and round 5's Nifty closes for the betas. Read at the
close of expiry day t, traded at the close of day t + 1 (rule 1).

## The score (fixed now)

Round 170's combined score, passed through `betaneutral.wrap` as in round 167: beta is the slope of the share's daily
return on the Nifty's over the last 252 share-file days (at least 200), and the score is the residual of a
cross-sectional regression of the combined score on beta with a constant. Higher is bought.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`, with round 10's costs, judged beyond the
market with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
