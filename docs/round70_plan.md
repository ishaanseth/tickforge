# Round 70 plan: futures volume shocks and open-interest growth, fitted on eleven years

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md), on round
66's data (NSE's daily F&O files from January 2010).

## Where the ideas come from (METHOD rule 3)

- **139. High-volume return premium:** Gervais, Kaniel and Mingelgrin (2001) found that stocks whose trading jumped
  over a week earn more the next month, as the attention brings new buyers. Here the trading is the stock's futures:
  the score is the number of futures contracts traded (all expiries) over the last 5 trading days to the expiry
  day's close, over the daily average of the 50 trading days before them, times 5. Round 18 ran a share-volume
  version on 2009 to 2016 only, where it did not qualify; it was never run on 2017 on.
- **140. Open-interest growth:** Hong and Yogo (2012) found that growth in futures open interest predicts futures
  returns, as hedgers' and speculators' demand shows up in positions before prices. The score is the stock's total
  futures open interest (all expiries) on the expiry day over its total on the previous expiry day, less 1. Round 10's
  build-up rule (idea 60) used open interest only together with the price move; this score is open interest alone.

No earlier test on 2021 to 2026 shaped either choice.

## The bar (METHOD rule 4)

138 tests so far; round 70 adds 2 ideas, so **140 tests**, and the bar is **0.05 / 140 = 0.000357** for each, with
the bootstrap and 1.5-times-costs checks.

## The book, grid, fit and test

As round 66: round 10's long-short stock futures from the close after each expiry to the next expiry, beyond the
market, buying the highest scores; N = 10 or 20 (4 grid points in all); fit on expiries February 2010 to December
2020; each frozen rule tested once on January 2021 to November 2026 under rule 4. A stock needs futures data on at
least 80% of the days each score looks at.
