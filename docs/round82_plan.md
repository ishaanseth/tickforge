# Round 82 plan: slow-reacting shares and erratic trading

Written and committed before these rules were run on any years, under [`METHOD.md`](METHOD.md), on round 66's data.

## Where the ideas come from (METHOD rule 3)

- **162. Price delay** (Hou and Moskowitz 2005, *Market frictions, price delay, and the cross-section of expected
  stock returns*): shares whose prices take longest to reflect market news earn more, as pay for being neglected and
  hard to trade. Delay is how much of a stock's daily return lagged market returns explain beyond today's market
  return.
- **163. Erratic trading** (Chordia, Subrahmanyam and Anshuman 2001, *Trading activity and expected stock returns*):
  shares whose trading varies most from day to day earn less. The paper's sign is fixed here: buy the steadiest,
  sell the most erratic.

No round has used either measure, and neither was chosen from a result of this project, so both are new (162 and
163), with a real fit on 2010 to 2020.

## The bar (METHOD rule 4)

161 tests so far; round 82 adds 2 ideas, so **163 tests**, and the bar is **0.05 / 163 = 0.000307**, with the
bootstrap and 1.5-times-costs checks.

## Scores, read at each monthly expiry's close

- **162:** over the previous 250 F&O file days (at least 150 with a return), regress the stock future's daily return
  (round 78's daily returns) on the Nifty future's return that day, and again on that day's and the 4 previous days'.
  Delay = 1 − R² of the first / R² of the second. Buy the highest delay, sell the lowest.
- **163:** over the previous 250 share-file days (at least 150 with trading), the standard deviation of the share's
  daily rupees traded over their mean. Buy the lowest, sell the highest.

## Book, grid, fit and test

- **The book:** round 10's long-short stock futures from the close after each monthly expiry to the next, beyond the
  market, on round 66's context from 2010 (`futbook`).
- **Grid:** N = 10 or 20 a side, for each idea.
- **Data check:** the median fit period must have at least 4N stocks with a score.
- **Fit** on expiries February 2011 (after a year of history) to December 2020 (t of at least 2, more than half the
  years up, at most 10% skipped; the best fit Sharpe frozen with its beta), the fit years before costs as a
  description, then **one test** of each frozen rule on January 2021 to November 2026 under rule 4.
