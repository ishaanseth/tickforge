# Round 89 plan: last fortnight's winners, held for a month

Written and committed before this rule was run on the test years, under [`METHOD.md`](METHOD.md), on round 66's data.

## Where the idea comes from (METHOD rule 3)

Round 78 bought last week's or fortnight's losers among stock futures and sold the winners, rebalancing every 5 or
10 days. On 2010 to 2020 that lost before costs too: the winners kept winning, by 8% to 18% a year before costs. The
trading every week or two cost about as much, so the opposite rule would have kept almost nothing. This round keeps
the fortnight's reading but trades it only once a month, in round 10's monthly book, so the costs are about a
quarter as large.

**This idea was chosen after seeing round 78's fit years**, so it is a new idea (173) and those years are not new to
it: the fit below is a formality that fixes N and the beta, and the test on 2021 to 2026 is its only real evidence. No
test on 2021 to 2026 shaped it.

## The bar (METHOD rule 4)

172 tests so far; round 89 adds 1 idea, so **173 tests**, and the bar is **0.05 / 173 = 0.000289**, with the
bootstrap and 1.5-times-costs checks.

## The idea (173), book, grid, fit and test

- **The score, at each monthly expiry's close:** the stock future's return over the last 10 F&O days (round 78's
  daily returns, every day needed). Buy the highest, sell the lowest.
- **The book:** round 10's long-short stock futures from the close after the expiry to the next one, beyond the
  market, on round 66's context (`futbook`). N = 10 or 20.
- **Fit** on expiries February 2010 to December 2020 (a formality: t of at least 2, more than half the years up, at
  most 10% skipped; the best fit Sharpe frozen with its beta), then **one test** on January 2021 to November 2026
  under rule 4.
