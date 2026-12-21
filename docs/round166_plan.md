# Round 166 plan: selling stock futures after a jump on heavy trading

Written and committed before this rule was run on any years beyond the fits of rounds 161 and 164, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 161 bought, among the 200 most traded NSE shares, those that rose most against the Nifty in the three days
around their heaviest trading day of the last three months. On 2010 to 2020 they lagged the market by 13.0% a year
before costs; round 164's baseline showed that the whole 200-share basket lagged by 5.8%, so these risers did about
7 points a year worse than an average share (round 162 found that the biggest fallers did not). Round 8's book can
only buy. This round sells the stock futures whose shares jumped most on their heaviest trading day, against a long
position in Nifty futures, as round 20's book does. It was chosen from those fit results and from nothing in the test
years (none of rounds 161, 162 and 164 tested anything). Its fit years, 2016 to 2020, fall inside theirs, so the fit
says little; only the test counts. It is idea 256.

## The bar (METHOD rule 4)

255 tests so far; round 166 adds 1 idea, so **256 tests**, and the bar is **0.05 / 256 = 0.000195**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 133's split-adjusted share returns matched to stock-futures symbols, round 132's rupees traded (NSE share
files, 2014 on), round 5's Nifty closes, and round 10's futures, periods and costs. A signal read at the close of
expiry day t uses share-file days up to and including t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

Round 161's score: over the last 63 share-file days ending at t, the day e with the largest abnormal trading (rupees
traded over the median of the 60 share-file days before it, at least 40 with trading), if that is at least 3 and
e + 1 is no later than t; the score is the share's return less the Nifty's summed over days e - 1, e and e + 1.

## The book (fixed now)

Round 20's book, as in round 163: at each monthly expiry, sell in equal rupees the n stock futures with the highest
score and buy Nifty futures of the same total, from the next close to the next expiry, with round 10's costs on the
stock futures and round 5's on the Nifty leg; a period with fewer than 4n scored futures is skipped. Judged beyond
the market with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of periods skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
