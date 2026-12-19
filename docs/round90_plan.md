# Round 90 plan: the index futures' premium as a crowding sign

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md), on round 5's index
closes and round 77's futures.

## Where the idea comes from (METHOD rule 3)

An index future should trade above the index by about the interest cost to expiry, less dividends. When it trades
richer than usual, buyers are paying up to be long with leverage; when cheaper, sellers are pressing. Research on
futures basis and sentiment (for example Bessembinder and Chan 1992; and Indian market commentary on the "Nifty
premium") reads a rich premium as crowded longs that tend to unwind. No round has timed an index on its own futures
premium (round 67's carry ranked stock futures). It was not chosen from a result of this project, so it is a new idea
(174), with a real fit.

## The bar (METHOD rule 4)

173 tests so far; round 90 adds 1 idea, so **174 tests**, and the bar is **0.05 / 174 = 0.000287**, with the
bootstrap and 1.5-times-costs checks.

## The rule

- **The reading on day t,** for Nifty and Bank Nifty each: the near future's close over the index close, less 1,
  annualised by the calendar days to its expiry; if fewer than 5 calendar days remain, the next month's future is
  used. Round 5's index closes and round 77's futures, both from day t.
- **The position:** short the index's near future when the reading is above its median of the previous 250 F&O days,
  long when below; read every H days and held from the close of day t+1 (rule 1). Round 77's book: each index beyond
  its own buy-and-hold future with beta frozen at fit, the two averaged.
- **Grid:** H = 5 or 20. 2 settings.

## Data check (before any fit)

At least 90% of fit-year F&O days must have a reading for each index.

## Fit and test

- Fit on months February 2011 (after 250 days) to December 2020. A setting qualifies with a Newey-West t of at least
  2, more than half the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its
  betas. Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
