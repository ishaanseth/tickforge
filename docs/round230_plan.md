# Round 230 plan: timing the Nifty with foreign investors' bond buying

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Rounds 93, 183, 190 and 191 used foreign portfolio investors' equity flows and found nothing. The same NSDL pages
also give their daily net investment in Indian debt, which no round has used. Foreign buying of rupee bonds tends to
come with a firmer rupee and easier financial conditions in India, which could carry over into equity prices; heavy
selling of rupee bonds would point the other way. The idea is this project's own reasoning, written before any look
at the debt figures, not taken from any test-year result, so it is idea 320, with a real fit.

## The bar (METHOD rule 4)

319 tests so far; round 230 adds 1 idea, so **320 tests**, and the bar is **0.05 / 320 = 0.000156**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 183's monthly NSDL pages (`data/fpi183/`, 2010 to 2026): for each reporting date, FPIs' net investment in
  debt (the "Debt" sub-total, stock exchange plus primary market, in rupees crore; the separate Debt-VRR and Hybrid
  lines from 2019 on are left out).
- At each month's last NSE trading day t, the month's reading is the sum of debt net investment over that calendar
  month's reporting dates before t (rule 2).

## The rule (fixed now)

Round 214's monthly timing book (`r138`): long the Nifty future from the close after t while the month's reading is
above the median of the previous 24 months' readings (at least 20 of them needed), otherwise flat or short, with round
5's futures costs and carry. Judged beyond the Nifty with the fit-year beta, frozen.

**Grid:** low = flat or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2012 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

Nothing: round 183's pages.
