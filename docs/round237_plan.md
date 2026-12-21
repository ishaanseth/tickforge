# Round 237 plan: Indian IT shares after Nasdaq moves

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The Nasdaq Composite's
daily closes were downloaded from Yahoo just before this plan was written; no return of the rule was looked at.

## Where the idea comes from (METHOD rule 3)

Rapach, Strauss and Zhou (2013, *International stock return predictability: what is the role of the United States?*)
found that lagged US returns predict other markets' returns, as if news reaches them slowly. India's large IT firms
earn most of their revenue from US clients and trade on the same themes as US technology shares. If Indian investors
are slow to price what a month of US technology moves means, the Nifty IT index should beat the Nifty after the
Nasdaq has risen. Round 6 timed Indian IT with the rupee; the Nasdaq as a sign for it has not been tested. The idea
comes from that paper, not from any test-year result of this project (round 234 tried a similar lag for copper and
metal shares and found nothing), so it is idea 327, with a real fit.

## The bar (METHOD rule 4)

326 tests so far; round 237 adds 1 idea, so **327 tests**, and the bar is **0.05 / 327 = 0.000153**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Yahoo's daily closes for the Nasdaq Composite (`^IXIC`) and round 6's Nifty IT index.
- At each month's last NSE trading day t, the Nasdaq's return over the last L months from the latest closes dated
  before t and before the month-end L months earlier (rule 2).

## The rule (fixed now)

Round 234's rule with the Nasdaq for copper and Nifty IT for Nifty Metal: from the close after t, hold the Nifty IT
basket against a Nifty futures short while the Nasdaq's L-month return is positive, nothing otherwise, until the next
month-end; round 6's costs. Judged beyond the Nifty with the fit-year beta, frozen.

**Grid:** L = 1 or 3 months. 2 settings.

## Data check, fit and test

As in round 234: at least 90% of fit months with a reading; fit on January 2009 to December 2020, qualifying with a
Newey-West t of at least 2 and more than half the calendar years up; the best fit Sharpe frozen with its beta and run
once on January 2021 to November 2026, passing only on rule 4.

## Cost of the data

Nothing.
