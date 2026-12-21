# Round 215 plan: timing the Nifty with the copper-to-gold ratio

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The daily closes of
COMEX copper and gold futures (HG=F and GC=F) are downloaded from Yahoo's chart service after this plan is committed.

## Where the idea comes from (METHOD rule 3)

Copper is bought by industry and gold is held against fear, so the ratio of their prices rises when the world expects
growth and falls when it seeks safety; it is widely watched as a sign for bond yields and stocks, and work on
industrial metals finds that copper's moves lead stock returns (for example Jacobsen, Marshall and Visaltanachoti
2019, *Stock Market Predictability and Industrial Metal Returns*). Round 86 tried oil and the dollar for the Nifty;
metals have not been tried here. The idea comes from that work, not from any test-year result of this project, so it
is idea 305, with a real fit.

## The bar (METHOD rule 4)

304 tests so far; round 215 adds 1 idea, so **305 tests**, and the bar is **0.05 / 305 = 0.000164**, with the
bootstrap and 1.5-times-costs checks.

## The reading

At each month's last NSE trading day t, the ratio of copper's to gold's close, each the latest US close dated before
t and no more than 7 calendar days old, against the same ratio at the latest closes before the month's last NSE day
three months earlier. The month reads **risk-on** when the ratio rose over those three months.

## The rule

Long the Nifty near future after risk-on months; otherwise flat or short. Traded at the next close (METHOD rule 1),
with round 138's Nifty futures book and costs, beyond the market with the fit beta. **Grid:** otherwise flat or short.
2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading.

## Fit and test

- Fit on January 2009 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
