# Round 197 plan: long-term winners against their return-based industry

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 192 bought the stock futures whose shares rose most over the three years before the last one and sold those
that fell most. On 2016 to 2020 it made 15.8% a year with 20 a side but with a t of 1.93, just short of 2, and a
fit-year beta of −0.42: part of what it held was a lean toward shares that move less with the market, the lean that
has failed every test so far (rounds 143, 156, 166, 181, 194). Measuring each share against its own industry takes out
much of that lean, because shares in one industry tend to have similar betas, and studies of momentum find the part
within industries the more persistent (Grundy and Martin 2001). This round scores each share by its long-term return
less its return-based industry's (round 146's clusters, as in round 174). It was chosen from round 192's fit result,
not from any test year, so it is idea 287, with a real fit.

## The bar (METHOD rule 4)

286 tests so far; round 197 adds 1 idea, so **287 tests**, and the bar is **0.05 / 287 = 0.000174**, with the
bootstrap and 1.5-times-costs checks.

## The rule

At each monthly expiry, round 174's grouping: stock-futures shares clustered into 20 groups by the correlation of
their market-adjusted daily returns over the last 250 share-file days (at least 200 present), average linkage. Each
share's score is round 192's long-term return (share-file days 253 to 756 before the signal, at least 80% present)
less the mean of its group peers' (groups of at least 3). Round 10's book buys the N highest and sells the N lowest.
**Grid:** N = 10 or 20. 2 settings.

## Data check, fit and test

Round 10's check: at most 10% of fit periods may have fewer than 4N scored futures. Fit on expiries July 2016 to
December 2020; a setting qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most
10% of periods skipped; the best fit Sharpe is frozen with its beta. The frozen rule runs once on January 2021 to
November 2026 and passes only on rule 4.
