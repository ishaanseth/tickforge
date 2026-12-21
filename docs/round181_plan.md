# Round 181 plan: following domestic institutions in index futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

NSE publishes each day how many index futures each participant group holds long and short. Domestic institutions
(DIIs: mutual funds, insurers, banks) are steady buyers into falls in the cash market and use index futures mostly to
adjust their market exposure; SEBI's studies of equity-derivative traders found that individuals lose while
institutions earn. Rounds 79, 80, 122 and 147 used the positions of FIIs, clients and proprietary desks; no round has
used DIIs'. Their net position is small against the market's but swings between about -20% and +17% of all index
futures open interest. This round follows it. This idea was not chosen from a test-year result of this project, so it
is idea 271, with a real fit.

## The bar (METHOD rule 4)

270 tests so far; round 181 adds 1 idea, so **271 tests**, and the bar is **0.05 / 271 = 0.000185**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

As round 147: NSE's participant-wise open interest files already in `data/nseoi/` (January 2012 on), and round 5's
daily Nifty futures book with round 138's roll costs. A reading from day t's file is read after day t's close and
traded at the close of day t + 1 (rule 1).

## The signal (fixed now)

DIIs' net index futures position = (DII long - DII short) / total index futures long contracts. **Up** when day t's
value is above the median of the previous 250 file days (at least 200 of them), **down** when at or below. Read every
H file days; the position is +1 when up and -1 when down until the next reading.

## The book

Long or short the Nifty future as above, judged beyond the market with the fit-year beta, frozen.

**Grid:** H = 5 or 20 days. 2 settings.

## Data check (before any fit)

At least 90% of fit days must have a reading, or the round stops.

## Fit and test

- Fit on April 2013 to December 2020 (the first year of files sets up the median). A setting qualifies with a
  Newey-West t of at least 2, more than half the calendar years up and at most 10% of months without a reading; the
  best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
