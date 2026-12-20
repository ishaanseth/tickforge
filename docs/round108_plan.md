# Round 108 plan: dividend growth

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 103's
Yahoo files and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Michaely, Thaler and Womack (1995) found that prices keep drifting for a year after a firm raises or cuts its
dividend, in the direction of the change, and later work found that firms raising dividends go on to earn more than
firms cutting them. Round 103 (idea 190) scored shares by the level of the dividend for the price and lost in the fit;
round 54 (idea 118) used the month a share pays. Neither used the change in what a firm pays. This idea did not come
from a result of this project; round 103's data made it cheap to run, and round 103's result was a loss for a
different score. It is idea 195.

## The bar (METHOD rule 4)

194 tests so far; round 108 adds 1 idea, so **195 tests**, and the bar is **0.05 / 195 = 0.000256**.

## Data

Round 103's Yahoo files in `data/div103/` (split-adjusted dividends with ex-dates).

## The score (fixed now)

At each monthly expiry day t: P = the sum of the share's dividends with ex-dates in the 365 days up to day t, and
Q = the sum with ex-dates in the 365 days before those. A share is scored only if Q is above zero; the score is
P / Q − 1 (−1 for a share that stopped paying). Buy the highest scores and sell the lowest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
