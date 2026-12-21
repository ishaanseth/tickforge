# Round 189 plan: timing the Nifty with the market's share of locked upper closes

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 186 found, on its fit years, that NSE shares closing locked at the top of their price band fell back sharply
afterwards, the mark of speculative buying that fades. Measures of speculative mood across the market (Baker and
Wurgler 2006, 2007) predict lower returns for the market as a whole. A month in which an unusually large share of
NSE's shares close locked at their upper limit is a month of speculative buying by that measure. Rounds 175 to 178
timed the Nifty with delivery share, turnover, skewness and variance; none used price-limit closes. This idea was
chosen from a fit-year result of this project (round 186), not from any test year, so it is idea 279, with a real
fit.

## The bar (METHOD rule 4)

278 tests so far; round 189 adds 1 idea, so **279 tests**, and the bar is **0.05 / 279 = 0.000179**, with the
bootstrap and 1.5-times-costs checks.

## The reading

Each calendar month, from round 185's cache of NSE's daily share files (EQ series): the number of locked upper closes
(round 185's definition) divided by the number of share-days with a close, over the month. Read at the month's last
share-file day, traded at the next close (rule 1). The month is **calm** when its reading is at or below the median of
the previous 24 months (at least 20 of them) and **frothy** when above.

## The book

Long the Nifty future while calm; while frothy, flat or short (round 175's daily Nifty futures book with round 138's
roll costs), judged beyond the market with the fit-year beta, frozen.

**Grid:** frothy = flat or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
