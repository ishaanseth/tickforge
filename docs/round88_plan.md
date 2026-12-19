# Round 88 plan: a learned combination of the stock-futures scores

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md), on round 66's data.

## Where the idea comes from (METHOD rule 3)

Gu, Kelly and Xiu (2020, *Empirical asset pricing via machine learning*) found that letting a model combine many
stock characteristics, retrained on past data only, predicts returns better than any one of them, with tree models
and regularised regressions doing best. Rounds 64 to 87 built 28 stock-futures scores and judged each alone. Round 50
averaged four fixed scores and round 55 weighted four by past slopes; no round has let a model learn from many. The
idea is not chosen from any result: every score enters, whatever its own fit said, and the model only ever sees
returns from before the month it predicts. So it is a new idea (172) with a real fit; rounds 64 to 87 still count as
the tests they were.

## The bar (METHOD rule 4)

171 tests so far; round 88 adds 1 idea, so **172 tests**, and the bar is **0.05 / 172 = 0.000291**, with the
bootstrap and 1.5-times-costs checks.

## The rule

- **Features, at each monthly expiry:** the 28 scores of rounds 64 to 87 that rank stock futures (listed in
  `r88.FEATURES`; round 75's churn score is left out, as it measured price, which round 76's score already is), each
  turned into its cross-sectional rank scaled to −0.5 to 0.5, with missing scores at 0.
- **Target:** the stock future's return over the next period (round 10's), ranked the same way.
- **Training:** before each period, the model is fitted on the features and targets of the previous 36 periods, all
  of whose returns were known at the signal close. Nothing later is ever used, in the fit years or the test.
- **Models (grid):** ridge regression (penalty 1.0), and gradient-boosted trees (scikit-learn's
  `HistGradientBoostingRegressor`, depth 3, 100 rounds, learning rate 0.05, seed 0).
- **The book:** round 10's long-short stock futures from the close after each expiry, buying the N highest
  predictions and selling the N lowest, beyond the market. N = 10 or 20. 4 settings in all.

## Data check (before any fit)

The median fit period must have at least 4N stocks with a prediction, and the 28 scores must each be present for at
least half the stocks in the median fit period.

## Fit and test

- Fit on expiries February 2014 (after 36 training periods from February 2011) to December 2020. A setting
  qualifies with a Newey-West t of at least 2, more than half the years up and at most 10% skipped; the best fit
  Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule, retraining every month on the previous 36 periods as above, runs once on January 2021 to November
  2026 and passes only on rule 4.
