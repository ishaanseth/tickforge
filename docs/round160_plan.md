# Round 160 plan: continuing overreaction in the 200 most traded shares

Written and committed before this rule was run on any years beyond round 148's fit, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 148 tested Byun, Lim and Yun's (2016) continuing overreaction on stock futures. On 2016 to 2020 it pointed the
paper's way before costs (12.3% a year with 20 a side, t about 1.4) but was too noisy to qualify. Stock futures cover
only about 180 large shares, and their book pays to short. Round 8's book holds the 200 most traded NSE shares,
including midcaps without futures, bought against a short in the Nifty, and its share files go back to 2007, so it
can be fitted on eleven years. This round runs the same score on that book. It was chosen after round 148's fit and
from nothing in the test years (round 148 tested nothing); because its fit years include round 148's, the fit says a
little less than a fresh one. It is idea 250.

## The bar (METHOD rule 4)

249 tests so far; round 160 adds 1 idea, so **250 tests**, and the bar is **0.05 / 250 = 0.000200**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's panel of split-adjusted NSE share returns and rupees traded (October 2007 on). The score uses the month-end
close; the basket is bought at the next day's close (rule 1), as round 8's book already does.

## The score (fixed now)

As round 148: split the 252 share-file days ending at the month end into 12 blocks of 21 days, block 1 the latest.
R_j = the compounded return in block j and V_j = rupees traded in it (at least 15 days with a return in every block).
CO = sum over j of (13 - j) x sign(R_j) x V_j / mean(V), over 78. Higher is bought.

## The book (fixed now)

Round 8's book: each month end, among the 200 most traded eligible shares, buy the N with the highest score in equal
weights at the next close against a short in Nifty futures of the same value, with round 8's costs (STT, stamp duty,
fees, 0.10% slippage, futures charges and the monthly roll). A month needs at least 2N scored eligible shares, or the
book stays as it was. Judged beyond the market with the fit-year beta, frozen.

**Grid:** N = 20 or 40. 2 settings.

## Data check (before any fit)

At least 90% of fit month ends must have at least 80 scored eligible shares, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
