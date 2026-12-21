# Round 186 plan: round 185's locked upper closes, with a data check on 5 purchases a month

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 185's idea (delayed price discovery after a close locked at the upper price limit; Kim and Rhee 1997, Chen,
Kim and Rhee 2005) stopped at its data check: 89.4% of fit months had 10 purchases against the 90% it needed, with a
median of 27.5. No return of that book was computed, on any years. This round runs the same rule with the data
check set at 5 purchases a month, enough for a spread of positions with 5- or 20-day holds. Because it follows a
failed check, it is a new idea, 276, with a real fit.

## The bar (METHOD rule 4)

275 tests so far; round 186 adds 1 idea, so **276 tests**, and the bar is **0.05 / 276 = 0.000181**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Exactly round 185's event, liquidity floor, purchase, hedge, sale, equal-weighted book and costs
([`round185_plan.md`](round185_plan.md)). **Grid:** H = 5 or 20 file days. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have 5 or more purchases, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
