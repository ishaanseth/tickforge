# Round 74 plan: price acceleration and return skewness, fitted on ten years

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md), on round
66's data.

## Where the ideas come from (METHOD rule 3)

- **146. Price acceleration:** Gettleman and Marks (2006) found that stocks whose momentum is speeding up (the last six
  months' return above the six months before) earn more than momentum alone explains. The score is the compounded
  share return over the last 126 trading days less that over the 126 before them.
- **147. Return skewness, avoided:** Boyer, Mitton and Vorkink (2010, *Expected Idiosyncratic Skewness*) and Amaya et
  al. (2015) found that stocks with highly skewed returns earn less, as investors overpay for lottery-like payoffs.
  The score is minus the skewness of the share's daily returns over the last 252 trading days. Round 15's lottery
  stocks (idea 76) and round 66's (idea 131) used the single largest day instead; neither was run on 2021 on.

Neither was run before in this repo, and no earlier test on 2021 to 2026 shaped either.

## The bar (METHOD rule 4)

145 tests so far; round 74 adds 2 ideas, so **147 tests**, and the bar is **0.05 / 147 = 0.000340** for each, with
the bootstrap and 1.5-times-costs checks.

## The book, grid, fit and test

As round 71: round 10's long-short stock futures from the close after each expiry, beyond the market, buying the
highest scores; N = 10 or 20 (4 grid points); fit on expiries February 2011 to December 2020; each frozen rule tested
once on January 2021 to November 2026 under rule 4. A score needs 80% of its days.
