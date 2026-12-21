# Round 196 plan: the 2-day RSI pullback rule on Nifty futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Connors and Alvarez (2009, *Short Term Trading Strategies That Work*) popularised buying an index after a sharp
two-day pullback, measured by a 2-day relative strength index (RSI) below 10, and selling once it bounces (RSI above
70). It is widely used and copied by retail traders, including in India, and has no academic test on the Nifty.
Round 5 tested buying after one large daily fall measured against the last 63 days; the RSI rule uses the last two
days' ups and downs and exits on a bounce rather than after a fixed number of days. This idea was not chosen from a
test-year result of this project, so it is idea 286, with a real fit.

## The bar (METHOD rule 4)

285 tests so far; round 196 adds 1 idea, so **286 tests**, and the bar is **0.05 / 286 = 0.000175**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

The Nifty 50's daily closes from round 5's Yahoo file (`data/india/nifty.json`). A state read at day t's close is
traded at the close of day t + 1 (rule 1), a day later than Connors' rule, in round 175's daily Nifty futures book
with round 138's roll costs, judged beyond the market with the fit-year beta, frozen.

## The rule (fixed now)

Wilder's 2-day RSI of the closes. The rule turns **in** when the RSI closes below a threshold L and turns **out**
when it closes above 70; in between it keeps its state. Long the Nifty future while in, flat while out.

**Grid:** L = 5 or 10. 2 settings.

## Data check (before any fit)

At least 95% of fit days must have a reading, or the round stops.

## Fit and test

- Fit on January 2008 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
