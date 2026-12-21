# Round 222 plan: prospect theory value in stock futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Barberis, Mukherjee and Wang (2016, *Prospect Theory and Stock Returns: An Application*) scored each stock by how a
prospect-theory investor would value its past five years of monthly returns, with loss aversion and overweighting of
rare outcomes, and found that stocks with high prospect theory value (PTV) earn less afterwards, in the US and in
most of 46 other markets. Yadav and Dixit (2024) found that PTV also carries information about later returns in
Indian shares. Round 151 tested salience theory and round 66 lottery stocks; PTV has not been tested here. The idea
comes from those papers, not from any test-year result of this project, so it is idea 312, with a real fit.

## The bar (METHOD rule 4)

311 tests so far; round 222 adds 1 idea, so **312 tests**, and the bar is **0.05 / 312 = 0.000160**, with the
bootstrap and 1.5-times-costs checks.

## The score

At each monthly expiry day t, each share's returns in the 60 whole calendar months before t's month, compounded from
round 134's daily share returns (a month needs at least 15 days; at least 48 months are needed). PTV is the cumulative
prospect theory value of those returns taken as equally likely outcomes, with Tversky and Kahneman's (1992)
parameters as in the paper: value v(x) = x^0.88 for gains and −2.25(−x)^0.88 for losses, and probability weights from
w(P) = P^γ / (P^γ + (1 − P)^γ)^(1/γ), with γ = 0.61 for gains and 0.69 for losses, applied to the decumulative
probabilities of the ranked outcomes. As in the paper, the stocks with the highest PTV are sold and the lowest bought.

## The rule

Round 10's long-short stock-futures book from the close after each monthly expiry to the next. **Grid:** N = 10 or 20
a side. 2 settings.

## Data check (before any fit)

Round 10's check: at most 10% of fit periods may have fewer than 4N scored futures.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of periods skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
