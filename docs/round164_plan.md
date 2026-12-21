# Round 164 plan: buying shares with no day of heavy trading

Written and committed before this rule was run on any years beyond the fits of rounds 161 and 162, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Rounds 161 and 162 found, on 2010 to 2020, that among the 200 most traded NSE shares those with a recent day of very
heavy trading lagged the market whichever way their price moved, before costs by 7% to 13% a year. Round 8's book can
only buy, so this round buys the other side of that pattern: the shares whose heaviest trading day in the last three
months was the least out of the ordinary, which drew the least attention. Round 18 found that shares whose trading
had dried up lost; this score is different, as it looks at the busiest day against its own usual level, not at the
level of trading. The idea was chosen from rounds 161 and 162's fit results and from nothing in the test years
(neither tested anything). Its fit uses the same years, so it says less than a fresh one. It is idea 254.

## The bar (METHOD rule 4)

253 tests so far; round 164 adds 1 idea, so **254 tests**, and the bar is **0.05 / 254 = 0.000197**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's panel of split-adjusted NSE share returns and rupees traded (October 2007 on). The score uses data to the
month-end close; the basket is bought at the next day's close (rule 1), as round 8's book does.

## The score (fixed now)

Over the last 63 share-file days ending at the month end, each day's abnormal trading is its rupees traded over the
median of the 60 share-file days before it (at least 40 with trading). The score is minus the largest abnormal
trading in the window, so the calmest shares score highest. Higher is bought.

## The book (fixed now)

Round 8's book, as in rounds 160 to 162: each month end, among the 200 most traded eligible shares, buy the N with the
highest score in equal weights at the next close against a short in Nifty futures of the same value, with round 8's
costs. A month needs at least 2N scored eligible shares, or the book stays as it was. Judged beyond the market with
the fit-year beta, frozen.

**Grid:** N = 20 or 40. 2 settings.

## Data check (before any fit)

At least 90% of fit month ends must have at least 80 scored eligible shares, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
