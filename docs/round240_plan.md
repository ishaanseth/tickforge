# Round 240 plan: FMCG shares against the Nifty after fear

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

When fear rises, investors move toward steady businesses, and if that move is slow, defensive sectors keep doing
better than the market for a while after fear is high. India's FMCG companies (food, soap, cigarettes) are the
market's classic shelter. Round 236 held midcaps after high India VIX and found a small, weak gain; this round asks the
opposite question with the defensive sector. It is chosen after round 236's fit, so it counts as a test (idea 330)
with a real fit.

## The bar (METHOD rule 4)

329 tests so far; round 240 adds 1 idea, so **330 tests**, and the bar is **0.05 / 330 = 0.000152**, with the
bootstrap and 1.5-times-costs checks.

## The rule (fixed now)

Round 236's rule with Nifty FMCG for the Nifty Midcap 50: from the close after each month's last NSE trading day,
hold the Nifty FMCG basket against a Nifty futures short of the same value while India VIX at that close is above the
median (or 75th percentile) of the previous 24 month-end closes, nothing otherwise; round 6's costs. Judged beyond the
Nifty with the fit-year beta, frozen.

**Grid:** median or 75th percentile. 2 settings.

## Data check, fit and test

As in round 236: at least 90% of fit months with a reading; fit on January 2010 to December 2020, qualifying with a
Newey-West t of at least 2 and more than half the calendar years up; the best fit Sharpe frozen with its beta and run
once on January 2021 to November 2026, passing only on rule 4.

## Cost of the data

Nothing.
