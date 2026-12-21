# Round 148 plan: continuing overreaction

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Byun, Lim and Yun (2016, Journal of Financial and Quantitative Analysis, "Continuing Overreaction and Stock Return
Predictability") score each share by a volume-weighted count of its up and down months over the past year: each
month's sign times its trading volume, over the year's average volume, with recent months weighted more. Shares that
kept rising on heavy trading are being bid up by overconfident investors and later fall back. The measure predicts
returns better than plain momentum: high continuing overreaction is followed by higher returns over the next months
and lower returns in later years. This round uses the one-month-ahead direction, high scores bought. Rounds 52
and 66 used plain momentum; no round has weighted the signs of past months by volume. This idea was not chosen from a
test-year result of this project, so it is idea 238, with a real fit.

## The bar (METHOD rule 4)

237 tests so far; round 148 adds 1 idea, so **238 tests**, and the bar is **0.05 / 238 = 0.000210**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 133's split-adjusted share returns matched to stock-futures symbols (round 8's calendar) and round 132's
rupees traded per share (NSE share files, 2014 on). A signal read at the close of expiry day t uses data up to and
including day t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

Split the 252 share-file days ending at t into 12 blocks of 21 days, block 1 the latest. For each block j, R_j = the
compounded share return and V_j = rupees traded (at least 15 days with both in the block). CO = sum over j of
(13 - j) x sign(R_j) x V_j / mean(V), over 78 (the sum of the weights); all 12 blocks are needed. Higher is bought.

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
