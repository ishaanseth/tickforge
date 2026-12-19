# Round 75 plan: futures churn and news-day drift, fitted on ten years

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md), on round
66's data.

## Where the ideas come from (METHOD rule 3)

- **148. Low futures churn:** stocks whose derivatives are traded far more than they are held draw speculators, and
  speculative demand is followed by low returns (Baker and Stein 2004; Hong and Stein 2007). The score is minus the
  stock's futures contracts traded over the last 21 trading days over its mean futures open interest on those days.
  Round 43's idea 107 compared futures trading with the share's own trading on 2016 to 2020 only; this score uses
  open interest instead and was never run.
- **149. News-day drift:** Chan (2003, *Stock Price Reaction to News and No-News*) found that prices drift after moves
  that come with news. Without news data, a news day here is one in the last 21 trading days when the stock's futures
  traded more than twice their mean over the 50 days before that month; the score is the sum of the share's returns on
  those days (0 if there were none, with at least one needed for a score). The book buys the highest.

Neither was run before in this repo, and no earlier test on 2021 to 2026 shaped either.

## The bar (METHOD rule 4)

147 tests so far; round 75 adds 2 ideas, so **149 tests**, and the bar is **0.05 / 149 = 0.000336** for each, with
the bootstrap and 1.5-times-costs checks.

## The book, grid, fit and test

As round 66: round 10's long-short stock futures from the close after each expiry, beyond the market, buying the
highest scores; N = 10 or 20 (4 grid points); fit on expiries February 2010 to December 2020; each frozen rule tested
once on January 2021 to November 2026 under rule 4. A score needs futures data on 80% of its days.
