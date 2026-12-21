# Round 156 plan: shares that hold up when liquidity dries up

Written and committed before this rule was run on any years beyond round 155's fit, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 155 bought the stock futures whose shares fell most when the market's liquidity dried up and sold those that
held up, after Acharya and Pedersen (2005). On its fit years, 2016 to 2020, it lost 29.3% and 19.7% a year before
costs (Newey-West t -2.87 and -2.63) and was down in all five years. This round takes the reverse rule as a new
idea, chosen from round 155's fit result and from nothing in the test years (round 155 tested nothing). Its fit is
the same years, so it says little beyond round 155's; only the test counts. It is idea 246.

## The bar (METHOD rule 4)

245 tests so far; round 156 adds 1 idea, so **246 tests**, and the bar is **0.05 / 246 = 0.000203**, with the
bootstrap and 1.5-times-costs checks.

## Data, timing and score

As round 155 (`scripts/round3/r155.py`), unchanged, except that the shares that **hold up best** when the market
turns illiquid are bought: the score is minus round 155's, that is, the coefficient on the illiquidity innovation
itself.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought and the n lowest
sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the market with the
fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Fit and test

- Fit on expiries July 2016 to December 2020 (round 155's data check applies). A setting qualifies with a Newey-West
  t of at least 2, more than half the calendar years up and at most 10% of months skipped; the best fit Sharpe is
  frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
