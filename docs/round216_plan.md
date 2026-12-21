# Round 216 plan: timing the Nifty with US credit

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The daily closes of the
iShares high-yield corporate bond ETF (HYG) and 7-10 year Treasury ETF (IEF), with Yahoo's dividend-adjusted closes,
are downloaded from Yahoo's chart service after this plan is committed.

## Where the idea comes from (METHOD rule 3)

Credit spreads carry news about the economy and about investors' appetite for risk that stock prices take up slowly:
Gilchrist and Zakrajšek (2012, *Credit Spreads and Business Cycle Fluctuations*) found that the excess bond premium
predicts activity and stock returns, and work on bond and stock markets finds that bond returns lead stock returns
(for example Hong, Torous and Valkanov 2007, on industries leading the market, and studies of credit leading
equity). Indian shares depend on foreign money that flees in global risk-off spells. US credit has not been tried
here. The idea comes from that literature, not from any test-year result of this project, so it is idea 306, with a
real fit.

## The bar (METHOD rule 4)

305 tests so far; round 216 adds 1 idea, so **306 tests**, and the bar is **0.05 / 306 = 0.000163**, with the
bootstrap and 1.5-times-costs checks.

## The reading

At each month's last NSE trading day t, HYG's dividend-adjusted close over IEF's, each the latest US close dated
before t and no more than 7 calendar days old, against the same ratio at the latest closes before the month's last
NSE day three months earlier. The month reads **risk-on** when the ratio rose, that is, when high-yield bonds beat
Treasuries over those three months. (Yahoo adjusts past closes for later dividends; the ratio's change over three
months uses only prices up to t, and the adjustment scales both ends of each three-month span alike.)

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
