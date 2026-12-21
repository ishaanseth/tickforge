# Round 174 plan: reversal within return-based industries

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Hameed and Mian (2015, Journal of Finance, "Industries and Stock Return Reversals") found that short-term reversal is
far stronger and steadier within industries than across the market: a stock that rose more than its industry over the
past month tends to give it back, while industry-wide moves carry on. Last month's raw losers (round 8's idea 51) and
residuals from the market (round 49) mix the two. NSE files carry no industry codes, so this round uses round 146's
industries learned from returns: stocks are clustered each month on 250 days of market-adjusted returns into 20
groups. Round 146 used these groups for industry momentum; no round has used them for reversal. This idea was not
chosen from a test-year result of this project, so it is idea 264, with a real fit.

## The bar (METHOD rule 4)

263 tests so far; round 174 adds 1 idea, so **264 tests**, and the bar is **0.05 / 264 = 0.000189**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 133's split-adjusted share returns matched to stock-futures symbols. A signal read at the close of expiry day t
uses data up to and including day t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

- Groups: round 146's clustering, unchanged (average linkage on one minus the correlation of market-adjusted daily
  returns over 250 share-file days, at least 200 per stock, 20 groups; groups of fewer than 3 are dropped).
- Each stock's 21-day return: compounded over the last 21 share-file days, at least 15 with a return.
- Score = minus (the stock's 21-day return less the mean 21-day return of the other stocks in its group). Higher is
  bought.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`, with round 10's costs, judged beyond the
market with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
