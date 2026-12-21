# Round 163 plan: selling stock futures after a day of very heavy trading

Written and committed before this rule was run on any years beyond the fits of rounds 161 and 162, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Rounds 161 and 162 found, on 2010 to 2020, that among the 200 most traded NSE shares those with a recent day of very
heavy trading lagged the market whichever way their price had moved around that day (before costs, the biggest
risers by 13.0% a year and the biggest fallers by 6.8% to 7.0%). Barber and Odean (2008) found that attention-
grabbing events draw in buyers who push prices too high, which fits that pattern. Round 19 also found, on 2016 to
2020, that buying stock futures whose trading had jumped lost. This round sells the stock futures whose shares had
the heaviest trading day, against a long position in Nifty futures, so that it can bet against them as round 8's
long-only book cannot. It was chosen from those fit results and from nothing in the test years (rounds 161 and 162
tested nothing). Its fit years, 2016 to 2020, fall inside theirs, so the fit says little; only the test counts. It
is idea 253.

## The bar (METHOD rule 4)

252 tests so far; round 163 adds 1 idea, so **253 tests**, and the bar is **0.05 / 253 = 0.000198**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 132's rupees traded per share (NSE share files, 2014 on) and round 10's stock futures, Nifty futures, periods
and costs. A signal read at the close of expiry day t uses share-file days up to and including t and trades at the
close of day t + 1 (rule 1).

## The score (fixed now)

Over the last 63 share-file days ending at t, each day's abnormal trading is its rupees traded over the median of the
60 share-file days before it (at least 40 with trading). The score is the largest abnormal trading in the window.

## The book (fixed now)

Round 20's book: at each monthly expiry, sell in equal rupees the n stock futures with the highest score and buy
Nifty futures of the same total, from the next close to the next expiry, with round 10's costs on the stock futures
and round 5's on the Nifty leg; a period with fewer than round 10's minimum multiple of n scored futures is skipped.
Judged beyond the market with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of periods skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
