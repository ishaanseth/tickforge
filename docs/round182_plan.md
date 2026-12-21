# Round 182 plan: foreign investors' stock futures positions as a market signal

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Foreign portfolio investors are the best-informed large group in Indian derivatives by SEBI's studies, and their
flows lead Indian market returns (Froot, O'Connell and Seasholes 2001 found that foreign flows into emerging markets
predict returns). NSE's participant files report their positions in stock futures as well as index futures. Rounds 79
and 80 used FIIs' index futures, round 122 their index options; no round has used their stock futures. Their net
long share of stock futures, across all stocks, is a broad read of how they are positioned in single names. This
round follows it in the Nifty future. This idea was not chosen from a test-year result of this project, so it is idea
272, with a real fit.

## The bar (METHOD rule 4)

271 tests so far; round 182 adds 1 idea, so **272 tests**, and the bar is **0.05 / 272 = 0.000184**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

As round 181: NSE's participant-wise open interest files in `data/nseoi/` (January 2012 on), and round 5's daily
Nifty futures book with round 138's roll costs. A reading from day t's file is read after day t's close and traded at
the close of day t + 1 (rule 1).

## The signal (fixed now)

FIIs' long share of stock futures = FII stock futures long / (long + short). **Up** when day t's value is above the
median of the previous 250 file days (at least 200 of them), **down** when at or below. Read every H file days; the
position is +1 when up and -1 when down until the next reading.

## The book

Long or short the Nifty future as above, judged beyond the market with the fit-year beta, frozen.

**Grid:** H = 5 or 20 days. 2 settings.

## Data check (before any fit)

At least 90% of fit days must have a reading, or the round stops.

## Fit and test

- Fit on April 2013 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
