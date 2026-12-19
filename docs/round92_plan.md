# Round 92 plan: futures open interest against share trading ("days to cover")

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md), on round 66's data.

## Where the idea comes from (METHOD rule 3)

Hong, Li, Ni, Scheinkman and Yan (2016, *Days to cover and stock returns*) found that short interest divided by
daily share trading, the days it would take short sellers to buy back, predicts low returns better than short
interest alone. India has no daily short-interest series, but stock futures open interest is the main place
leveraged bets on a share sit. The idea: shares whose futures open interest is large against their daily share
trading are crowded and do worse. Round 70 used the growth in open interest and round 43 futures trading against
share trading; no round has used the level of open interest against share trading. It was not chosen from a result
of this project, so it is a new idea (176), with a real fit.

## The bar (METHOD rule 4)

175 tests so far; round 92 adds 1 idea, so **176 tests**, and the bar is **0.05 / 176 = 0.000284**, with the
bootstrap and 1.5-times-costs checks.

## The rule

- **The score at each monthly expiry's close:** the rupee value of the stock's total futures open interest that day
  (open interest in shares, all expiries, times the near future's price) over the average daily rupees traded in its
  share over the previous 20 share-file days (at least 15). Open interest is counted in shares in both of NSE's file
  formats. Buy the lowest, sell the highest.
- **The book:** round 10's long-short stock futures from the close after the expiry to the next one, beyond the
  market, on round 66's context (`futbook`). N = 10 or 20.

## Data check, fit and test

- The median fit period must have at least 4N stocks with a score.
- Fit on expiries February 2010 to December 2020 (t of at least 2, more than half the years up, at most 10% skipped;
  the best fit Sharpe frozen with its beta), the fit years before costs as a description, then **one test** on
  January 2021 to November 2026 under rule 4.
