# Round 239 plan: Indian auto shares after oil falls

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). Brent's daily closes are
downloaded from Yahoo after this plan is committed.

## Where the idea comes from (METHOD rule 3)

Driesprong, Jacobsen and Maat (2008, *Striking oil: another puzzle?*) found that oil price changes predict stock
returns a month later in many countries, as if investors take time to work out what oil means for earnings. India
imports most of its oil, and car and two-wheeler makers gain when fuel gets cheaper. Round 86 timed the whole Nifty
with oil and found nothing; oil as a sign for the auto sector against the Nifty has not been tested. The idea comes
from that paper, not from any test-year result of this project (rounds 234, 237 and 238 tried similar lags for other
sectors and found nothing in their fits), so it is idea 329, with a real fit.

## The bar (METHOD rule 4)

328 tests so far; round 239 adds 1 idea, so **329 tests**, and the bar is **0.05 / 329 = 0.000152**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Yahoo's daily closes for Brent crude futures (`BZ=F`) and round 6's Nifty Auto index.
- At each month's last NSE trading day t, Brent's return over the last L months from the latest closes dated before t
  and before the month-end L months earlier (rule 2).

## The rule (fixed now)

Round 234's rule with Brent for copper and Nifty Auto for Nifty Metal, signed the other way: from the close after t,
hold the Nifty Auto basket against a Nifty futures short while Brent's L-month return is negative, nothing otherwise,
until the next month-end; round 6's costs. Judged beyond the Nifty with the fit-year beta, frozen.

**Grid:** L = 1 or 3 months. 2 settings.

## Data check, fit and test

As in round 234: at least 90% of fit months with a reading; fit on January 2009 to December 2020, qualifying with a
Newey-West t of at least 2 and more than half the calendar years up; the best fit Sharpe frozen with its beta and run
once on January 2021 to November 2026, passing only on rule 4.

## Cost of the data

Nothing.
