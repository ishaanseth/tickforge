# Round 199 plan: round 198's market breadth, with a floor of 5,000 share-days

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 198's idea (breadth: advances less declines over their sum among NSE share-days with at least Rs 50 lakh
traded; Zweig 1986) stopped at its data check: its floor of 10,000 counted share-days a month was too high for 2011 to
2014, and with the 24-month history rule only 56% of fit months had a
reading. No return of that rule was computed, on any years. This round runs the same rule with the floor at 5,000
share-days, which every month from 2008 to 2020 clears (the lowest had 5,234). Because it follows a failed check, it is a new idea, 289, with a real fit.

## The bar (METHOD rule 4)

288 tests so far; round 199 adds 1 idea, so **289 tests**, and the bar is **0.05 / 289 = 0.000173**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Exactly round 198's reading, book and grid ([`round198_plan.md`](round198_plan.md)), with a month's reading needing
at least 5,000 counted share-days. **Grid:** narrow = flat or short. 2 settings.

## Data check, fit and test

At least 90% of fit months must have a reading, or the round stops. Fit on January 2010 to December 2020; a setting
qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most 10% of months without a
reading; the best fit Sharpe is frozen with its beta. The frozen rule runs once on January 2021 to November 2026 and
passes only on rule 4.
