# Round 73 plan: basis momentum in stock futures, fitted on ten years

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md), on round
66's data.

## Where the idea comes from (METHOD rule 3)

Boons and Prado (2019, *Basis-Momentum*, Journal of Finance) found that in commodity futures, the difference between
the past year's return of the nearest contract and that of the next one predicts returns better than momentum or the
basis itself: it captures pressure from hedgers and speculators that the curve has not yet priced. Stock futures have
the same two-contract curve. This was never run before in this repo, and no earlier test on 2021 to 2026 shaped it;
rounds 41 and 42's basis level (ideas 105 and 106) and round 67's carry are different scores.

## The bar (METHOD rule 4)

144 tests so far; round 73 adds 1 idea, so **145 tests**, and the bar is **0.05 / 145 = 0.000345**, with the
bootstrap and 1.5-times-costs checks.

## The idea (145), book, grid, fit and test

- **The score, on each monthly expiry day E:** over the last 252 trading days to E's close, each day's return of the
  stock future that was nearest on the day before (the earliest expiry after that day) less the same day's return of
  the one after it, both read from the same two contracts on both days; the score is the compounded near-contract
  return less the compounded next-contract return. A stock needs both returns on 80% of the days. Moves beyond 20% in
  a day are left out, as round 10 does for futures without a share return.
- **The book:** round 10's long-short stock futures from the close after E, buying the highest scores, N = 10 or 20,
  beyond the market. Fit on expiries February 2011 to December 2020; the frozen rule tested once on January 2021 to
  November 2026 under rule 4.
