# Round 136 plan: call against put open-interest growth in stock options

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Fodor, Krieger and Doran (2011, Journal of Banking and Finance, "Do option open-interest changes foreshadow future
equity returns?") found that US shares whose call open interest grew faster than their put open interest over the
past week earned more afterwards, and those with faster put growth earned less: informed traders build option
positions before the share moves. Earlier rounds used option trading volume (81), put-call ratios (10, 68, 77) and
futures open interest (70, 77), but not the growth of calls against puts in stock options. This idea was not chosen
from a test-year result of this project, so it is idea 226, with a real fit.

## The bar (METHOD rule 4)

225 tests so far; round 136 adds 1 idea, so **226 tests**, and the bar is **0.05 / 226 = 0.000221**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- NSE's daily F&O files already in `data/nsefo/` (May 2016 on): for each stock (OPTSTK / STO rows), the open interest
  of each option, summed by expiry and by call or put.
- At expiry day t, only options expiring after t are counted, at day t and at the share-file day 5 F&O days before t,
  so the expiring month's unwinding does not enter. A signal read at the close of day t trades at the close of day
  t + 1 (rule 1).

## The score (fixed now)

Score = log(C_t / C_(t-5)) - log(P_t / P_(t-5)), where C and P are the total call and put open interest in the stock's
options expiring after t; both must be positive on both days. Higher is bought.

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
