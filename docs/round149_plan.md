# Round 149 plan: closes below the day's midpoint

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Johnston (2019, Purdue dissertation, "A High-Low Price Anomaly") adds up, over a month, the gap between the return
on the midpoint of each day's high and low and the return on the close. When the close keeps rising faster than the
midpoint, the close is being pushed up late in the day and the share later earns less, which he ties to short-sale
limits slowing the correction of overpricing; when the midpoint outruns the close, later returns are higher.
Pagonidis (2014, "The IBS Effect") finds the same direction day by day in equity ETFs: a close near the day's low is
followed by gains, a close near the high by losses.

Summed over a month, Johnston's daily gaps telescope to the end gap minus the start gap, which rests on two days.
This round uses the steadier version of the same quantity, fixed now: the average over the month of each day's log
gap between the midpoint and the close. A share that keeps closing below the middle of its day's range is bought,
one that keeps closing above it is sold. No earlier round used the day's high and low. This idea was not chosen from a
test-year result of this project, so it is idea 239, with a real fit.

## The bar (METHOD rule 4)

238 tests so far; round 149 adds 1 idea, so **239 tests**, and the bar is **0.05 / 239 = 0.000209**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

NSE share files (EQ series, 2014 on), each day's high, low and close per stock-futures symbol. A signal read at the
close of expiry day t uses share-file days up to and including t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

For each share-file day with high H, low L and close C all positive and H >= C >= L, g = ln(((H + L) / 2) / C).
The score is the mean of g over the last 21 share-file days ending at t, with at least 15 valid days. Higher is
bought. A split changes H, L and C together, so g needs no adjustment.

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
