# Round 214 plan: timing the Nifty with the US yield curve

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The daily closes of the
US 10-year Treasury yield index (^TNX) and the 13-week Treasury bill index (^IRX) are downloaded from Yahoo's chart
service after this plan is committed.

## Where the idea comes from (METHOD rule 3)

The slope of the yield curve tracks the business cycle and has predicted stock returns: a steep curve comes with
higher expected returns (Campbell 1987; Fama and French 1989), and a flat or inverted one has led US recessions.
Indian shares move with world growth and foreign money. Round 95 timed the Nifty with the 10-year yield's own moves;
the slope between long and short US rates has not been tested here. The idea comes from that literature, not from any
test-year result of this project, so it is idea 304, with a real fit.

## The bar (METHOD rule 4)

303 tests so far; round 214 adds 1 idea, so **304 tests**, and the bar is **0.05 / 304 = 0.000164**, with the
bootstrap and 1.5-times-costs checks.

## The reading

At each month's last NSE trading day t, the term spread: ^TNX less ^IRX, each the latest US close dated before t and no
more than 7 calendar days old. The month reads **steep** when the spread is above the median of the previous 24
monthly readings (at least 20 needed).

## The rule

Long the Nifty near future after steep months; otherwise flat or short. Traded at the next close (METHOD rule 1), with
round 138's Nifty futures book and costs, beyond the market with the fit beta. **Grid:** otherwise flat or short.
2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
