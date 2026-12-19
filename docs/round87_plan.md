# Round 87 plan: rollover and build-up in each stock future

Written and committed before these rules were run on any years, under [`METHOD.md`](METHOD.md), on round 66's data.

## Where the ideas come from (METHOD rule 3)

Indian F&O desks read two things in every stock future near expiry. A high rollover, most of the open interest
already carried into next month, says traders are keeping their bets; with a rising price that is read as longs
staying in, with a falling price as shorts staying in. And "long build-up", price up with open interest up over the
month, is read as fresh buying, "short build-up" as fresh selling. Round 77 tested both readings on the index; no
round has ranked stock futures on them. Neither was chosen from a result of this project, so both are new (170 and
171), with a real fit on 2010 to 2020.

## The bar (METHOD rule 4)

169 tests so far; round 87 adds 2 ideas, so **171 tests**, and the bar is **0.05 / 171 = 0.000292**, with the
bootstrap and 1.5-times-costs checks.

## Scores, read at each monthly expiry E

- **170. Signed rollover:** on the trading day before E, the share of the stock's futures open interest in the
  next-month contract, times the sign of the near contract's price change from the previous expiry's close to that
  day. Buy the highest (heavy rollover after a rise), sell the lowest (heavy rollover after a fall).
- **171. Signed build-up:** from the previous expiry's close to E's close, the change in the stock's total futures
  open interest (as a log ratio), kept only where positive, times the sign of the near contract's price change.
  Buy the highest (long build-up), sell the lowest (short build-up). Price changes beyond ±40% (splits and bonuses,
  which also move open interest counted in shares) count as missing.

## Book, grid, fit and test

- **The book:** round 10's long-short stock futures from the close after E to the next expiry, beyond the market, on
  round 66's context from 2010 (`futbook`).
- **Grid:** N = 10 or 20 a side, for each idea.
- **Data check:** the median fit period must have at least 4N stocks with a score.
- **Fit** on expiries March 2010 to December 2020 (t of at least 2, more than half the years up, at most 10% skipped;
  the best fit Sharpe frozen with its beta), the fit years before costs as a description, then **one test** of each
  frozen rule on January 2021 to November 2026 under rule 4.
