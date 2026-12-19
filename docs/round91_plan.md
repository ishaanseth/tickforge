# Round 91 plan: timing the Nifty with how closely its stocks move together

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md), on round 66's data and
round 77's futures.

## Where the idea comes from (METHOD rule 3)

Pollet and Wilson (2010, *Average correlation and stock market returns*) found that when stocks move together more
closely than usual, the market's later returns are higher: rising correlation is a sign of rising aggregate risk,
which investors are paid to bear. No round has used correlation across stocks. It was not chosen from a result of
this project, so it is a new idea (175), with a real fit.

## The bar (METHOD rule 4)

174 tests so far; round 91 adds 1 idea, so **175 tests**, and the bar is **0.05 / 175 = 0.000286**, with the
bootstrap and 1.5-times-costs checks.

## The rule

- **The reading on day t:** over the previous 60 F&O days, the average pairwise correlation of the daily returns of
  the stock futures with all 60 days of returns (round 78's daily returns), computed as
  (variance of their equal-weighted average − average of their variances / N) / (square of their average volatility
  × (N − 1) / N).
- **The position:** long the Nifty near future when the reading is above its median of the previous 250 F&O days,
  short below; read every H days and held from the close of day t+1 (rule 1). Round 77's Nifty book, monthly returns
  beyond the buy-and-hold future with beta frozen at fit.
- **Grid:** H = 5 or 20. 2 settings.

## Data check (before any fit)

At least 90% of fit-year F&O days must have a reading from at least 50 stocks.

## Fit and test

- Fit on months March 2011 (after 60 and then 250 days) to December 2020. A setting qualifies with a Newey-West t of
  at least 2, more than half the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen
  with its beta. Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
