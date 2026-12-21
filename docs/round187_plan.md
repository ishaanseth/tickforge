# Round 187 plan: buying shares after a close locked at their lower price limit

Amended before any run: the first version said the purchase waits for a close not locked at the lower limit; a
purchase at a locked lower close fills, so it is made at the close of day t + 1.

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 186 found that liquid NSE shares bought after a close locked at the top of their price band lost money in
every fit year (2010 to 2020): the price overshot and came back. Those shares have no futures, so that fall cannot be
sold. The mirror case can be traded with a plain purchase: if a close locked at the bottom of the band is also an
overshoot, the shares should bounce. The price-limit studies (Kim and Rhee 1997; Chen, Kim and Rhee 2005) predict
the opposite, a further fall, so the sign is open. This idea was chosen from a fit-year result of this project
(round 186's fit), not from any test year, so it is idea 277, with a real fit.

## The bar (METHOD rule 4)

276 tests so far; round 187 adds 1 idea, so **277 tests**, and the bar is **0.05 / 277 = 0.000181**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 185's rule with the sides swapped ([`round185_plan.md`](round185_plan.md)): the event is a **locked lower
close** (close equal to the day's low, a fall within 0.25 percentage points of 2%, 5%, 10% or 20% and at least 1.9%),
with round 185's liquidity floor (median Rs 50 lakh a day over the previous 60 file days, at least 40 traded). The
share is bought at the first close from day t + 1 on (rule 1) at which it traded, within 5 file days, locked or not,
since a close locked at the lower limit has sellers left over and a purchase there fills; it is hedged with a Nifty
futures short, held H file days and sold at the first close, within 10 file days, that is not locked at the lower
limit (a locked lower close has no buyers for a sale). Equal-weighted book and costs as in round 185.

**Grid:** H = 5 or 20 file days. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have 5 or more purchases, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

