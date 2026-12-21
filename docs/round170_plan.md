# Round 170 plan: four weak fit-year signals combined

Written and committed before this rule was run on any years beyond the fits of rounds 146, 148, 158 and 169, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Four recent stock-futures scores pointed their papers' way on 2016 to 2020 without reaching a t of 2: peer momentum
from return-based industries (round 146, t 0.73 with 20 a side), continuing overreaction (round 148, t 0.99), the
trend in trading activity (round 158, t 0.53) and the call-put information ratio (round 169, t 1.06 with 10 a side).
They draw on different data (peers' returns, signed volume, trade counts, option open interest), so their errors
may partly cancel. Round 50 combined four earlier weak scores the same way; it qualified and then failed its test.
This round averages the four scores' ranks. It was chosen from those four fit results and from nothing in the test
years (none of the four tested anything). Because the four were picked for pointing the right way on the same fit
years, the combination's fit is flattered and says little; only the test counts. It is idea 260.

## The bar (METHOD rule 4)

259 tests so far; round 170 adds 1 idea, so **260 tests**, and the bar is **0.05 / 260 = 0.000192**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Each score exactly as its round computes it (`r146.py`, `r148.py`, `r158.py`, `r169.py`), all read at the close of
expiry day t and traded at the close of day t + 1 (rule 1).

## The score (fixed now)

Each period, each of the four scores is ranked across the stocks it scores and turned into a centred rank from
-0.5 (lowest) to +0.5 (highest), ties sharing the average rank. A stock's combined score is the mean of its centred
ranks over the scores it has, if it has at least 3 of the 4. Higher is bought.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought and the n lowest
sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the market with the
fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
