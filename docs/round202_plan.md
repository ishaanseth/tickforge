# Round 202 plan: the quarter's losers, held for two weeks or a month

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 200 bought the quarter's biggest losers among the 200 most traded NSE shares at each quarter turn and held them
5 trading days: before costs they beat the market by 3.6% to 4.6% a year on 2010 to 2020 (t 2.4 to 2.7, beta near
zero), but the share trades cost about two points a year of that. Each event pays the same costs however long it is
held, so if the bounce goes on past the first week, a longer hold keeps more of it. Round 184's April-only version
(tax-year losers held all of April) found nothing, so the bounce may also be gone by then. This round holds round
200's picks for 10 or 21 trading days. It was chosen from round 200's fit result, not from any test year, so it is
idea 292, with a real fit.

## The bar (METHOD rule 4)

291 tests so far; round 202 adds 1 idea, so **292 tests**, and the bar is **0.05 / 292 = 0.000171**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 200's universe, score, entry and book ([`round200_plan.md`](round200_plan.md)) with N = 20 (round 200's better
fit setting), held for H share-file days. **Grid:** H = 10 or 21. 2 settings.

## Data check, fit and test

Round 200's data check (passed: 200 scored shares at every fit quarter end). Fit on 2010 to 2020, monthly returns
beyond the market with the fit-year beta; a setting qualifies with a Newey-West t of at least 2 and more than half the
calendar years up; the best fit Sharpe is frozen with its beta. The frozen rule runs once on January 2021 to November
2026 and passes only on rule 4.
