# Round 212 plan: India against emerging markets, as a sign for the Nifty

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The iShares MSCI
Emerging Markets ETF's daily closes are downloaded from Yahoo's chart service after this plan is committed.

## Where the idea comes from (METHOD rule 3)

Country indexes show relative momentum: countries that beat other countries over the past year tend to keep doing so
for some months (Richards 1997; Asness, Moskowitz and Pedersen 2013, *Value and Momentum Everywhere*). Round 4 tested
time-series momentum on regional markets and round 5 trend rules on the Nifty itself; India's return against the rest
of the emerging markets, in a common currency, has not been tested here. The idea comes from that literature, not
from any test-year result of this project, so it is idea 302, with a real fit.

## The bar (METHOD rule 4)

301 tests so far; round 212 adds 1 idea, so **302 tests**, and the bar is **0.05 / 302 = 0.000166**, with the
bootstrap and 1.5-times-costs checks.

## The reading

At each month's last NSE trading day t, using only closes dated before t's month began (the last month is skipped, as
in the papers):

- India in dollars: the Nifty's close (round 5's Yahoo file) divided by the dollar-rupee close (round 6's Yahoo file),
  from the last trading day 13 months before to the last trading day one month before t's month.
- Emerging markets: the EEM ETF's close over the same span, each date taking the latest US close on or before it,
  no more than 7 calendar days old.

Relative momentum is India's dollar return less EEM's. Both are price returns, without dividends.

## The rule

Long the Nifty near future while India's relative momentum is positive; otherwise flat or short. Traded at the next
close (METHOD rule 1), with round 138's Nifty futures book and costs, beyond the market with the fit beta. **Grid:**
otherwise flat or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading.

## Fit and test

- Fit on January 2009 to December 2020 (round 5's Nifty file starts in September 2007). A setting qualifies with a
  Newey-West t of at least 2, more than half the calendar years up and at most 10% of months skipped; the best fit
  Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
