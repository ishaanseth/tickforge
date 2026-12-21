# Round 238 plan: Indian pharma shares after the rupee weakens

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Indian drug makers earn much of their revenue abroad, mostly in dollars, so a weaker rupee lifts their earnings.
Round 6's own idea 40 bought Nifty IT after the rupee weakened and made 8.8% a year on its fit at the 60-day setting
but fell short (t 1.85); exchange-rate news is known to reach exporters' prices slowly (the slow-diffusion argument
of Hong, Torous and Valkanov 2007 and Rapach, Strauss and Zhou 2013). The same rule on the other big exporting sector,
pharma, has not been tested. It is chosen after round 6's fit, so it counts as a test (idea 328) with a real fit.

## The bar (METHOD rule 4)

327 tests so far; round 238 adds 1 idea, so **328 tests**, and the bar is **0.05 / 328 = 0.000152**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 6's dollar-rupee closes (the last close strictly before each NSE day) and its Nifty Pharma index.
- At each month's last NSE trading day t, the rupee's change against the dollar over the last L months.

## The rule (fixed now)

Round 234's rule with the dollar-rupee rate for copper and Nifty Pharma for Nifty Metal: from the close after t, hold
the Nifty Pharma basket against a Nifty futures short while the dollar has risen against the rupee over the last L
months, nothing otherwise, until the next month-end; round 6's costs. Judged beyond the Nifty with the fit-year beta,
frozen.

**Grid:** L = 1 or 3 months. 2 settings.

## Data check, fit and test

As in round 234: at least 90% of fit months with a reading; fit on January 2009 to December 2020, qualifying with a
Newey-West t of at least 2 and more than half the calendar years up; the best fit Sharpe frozen with its beta and run
once on January 2021 to November 2026, passing only on rule 4.

## Cost of the data

Nothing.
